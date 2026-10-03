// SPDX-License-Identifier: GPL-2.0-only
// Supply a synthetic caller's preemption context; do not change the callee.
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"
#include <algorithm>
#include <functional>
#include <map>
#include <optional>
#include <set>
using namespace llvm;

// Compiler effect composition, not a verifier or a safety proof. Only an
// acyclic CFG with one exit delta is supported. Unknown control-flow effects
// leave the wrapper unchanged; the stock verifier decides admission.
struct Effect { int delta = 0, minimum = 0; };
static Effect then(Effect left, Effect right) {
  return {left.delta + right.delta,
          std::min(left.minimum, left.delta + right.minimum)};
}
class Effects {
  std::set<Function *> active;
  std::map<Function *, std::optional<Effect>> cache;
public:
  std::optional<Effect> function(Function *function) {
    if (function->getName() == "bpf_preempt_disable") return Effect{1, 0};
    if (function->getName() == "bpf_preempt_enable") return Effect{-1, -1};
    if (function->isDeclaration()) return Effect{};
    if (auto found = cache.find(function); found != cache.end()) return found->second;
    if (!active.insert(function).second) return std::nullopt;
    std::map<BasicBlock *, unsigned> state;
    std::map<BasicBlock *, Effect> effects;
    std::optional<Effect> result;
    // Recursively compose suffixes. A back edge, indirect source call, or
    // different preemption delta on two returning paths is not lowered.
    std::function<std::optional<Effect>(BasicBlock *)> block = [&](BasicBlock *bb)
        -> std::optional<Effect> {
      if (state[bb] == 1) return std::nullopt;
      if (state[bb] == 2) return effects[bb];
      state[bb] = 1;
      Effect prefix;
      for (Instruction &instruction : *bb) {
        auto *call = dyn_cast<CallBase>(&instruction);
        if (!call) continue;
        if (!isa<CallInst>(call)) return std::nullopt;
        Function *callee = call->getCalledFunction();
        if (!callee) {
          // Machine operations and stock helper calls have no preemption
          // kfunc effect. A genuinely indirect source callback is unknown.
          Value *operand = call->getCalledOperand();
          if (!isa<InlineAsm>(operand) && !isa<ConstantExpr>(operand))
            return std::nullopt;
          continue;
        }
        auto next = this->function(callee);
        if (!next) return std::nullopt;
        prefix = then(prefix, *next);
      }
      auto *terminator = bb->getTerminator();
      if (isa<ReturnInst>(terminator)) {
        state[bb] = 2; effects[bb] = prefix; return prefix;
      }
      if (!isa<BranchInst>(terminator) && !isa<SwitchInst>(terminator))
        return std::nullopt;
      std::optional<Effect> suffix;
      for (unsigned i = 0; i < terminator->getNumSuccessors(); ++i) {
        auto next = block(terminator->getSuccessor(i));
        if (!next || (suffix && suffix->delta != next->delta))
          return std::nullopt;
        if (!suffix) suffix = next;
        else suffix->minimum = std::min(suffix->minimum, next->minimum);
      }
      if (!suffix) return std::nullopt;
      Effect value = then(prefix, *suffix);
      state[bb] = 2; effects[bb] = value; return value;
    };
    result = block(&function->getEntryBlock());
    active.erase(function);
    cache[function] = result;
    return result;
  }
};

static FunctionCallee preempt(Module &module, StringRef name) {
  LLVMContext &context = module.getContext();
  auto callee = module.getOrInsertFunction(name,
      FunctionType::get(Type::getVoidTy(context), false));
  auto *function = cast<Function>(callee.getCallee());
  function->setSection(".ksyms");
  if (!function->getSubprogram()) {
    auto *units = module.getNamedMetadata("llvm.dbg.cu");
    auto *unit = units && units->getNumOperands() ?
        dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
    if (!unit) report_fatal_error("entry context requires BTF debug metadata");
    DIBuilder debug(module, true);
    auto *prototype = debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr}));
    function->setSubprogram(debug.createFunction(unit->getFile(), name, name,
        unit->getFile(), 0, prototype, 0, DINode::FlagPrototyped,
        DISubprogram::SPFlagOptimized));
    debug.finalize();
  }
  return callee;
}

struct EntryContext : PassInfoMixin<EntryContext> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Function *entry = module.getFunction("f_probe_entry");
    if (!entry) return PreservedAnalyses::all();
    Effects effects;
    SmallVector<CallInst *, 4> calls;
    for (Instruction &instruction : instructions(entry))
      if (auto *call = dyn_cast<CallInst>(&instruction))
        if (Function *target = call->getCalledFunction();
            target && !target->isDeclaration()) calls.push_back(call);
    unsigned changed = 0;
    for (CallInst *call : calls) {
      auto effect = effects.function(call->getCalledFunction());
      if (!effect) continue;
      int incoming = std::max(0, -effect->minimum);
      int outgoing = incoming + effect->delta;
      if (!incoming && !outgoing) continue;
      IRBuilder<> before(call), after(call->getNextNode());
      before.SetCurrentDebugLocation(call->getDebugLoc());
      after.SetCurrentDebugLocation(call->getDebugLoc());
      for (int i = 0; i < incoming; ++i)
        before.CreateCall(preempt(module, "bpf_preempt_disable"));
      for (int i = 0; i < outgoing; ++i)
        after.CreateCall(preempt(module, "bpf_preempt_enable"));
      errs() << "entry_context target=" << call->getCalledFunction()->getName()
             << " incoming=" << incoming << " outgoing=" << outgoing << '\n';
      ++changed;
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-entry-context", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
                                               ArrayRef<PassBuilder::PipelineElement>) {
      if (name != "u-entry-context") return false;
      passes.addPass(EntryContext()); return true;
    });
  }};
}
