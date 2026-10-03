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
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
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

  // A caller can balance an unequal exit only when the return value
  // identifies its effect on every acyclic path. Keep the source body intact.
  std::optional<std::map<uint64_t, Effect>> returns(Function *function) {
    auto *type = dyn_cast<IntegerType>(function->getReturnType());
    if (!type || type->getBitWidth() > 64) return std::nullopt;
    std::map<uint64_t, Effect> outcomes;
    std::set<BasicBlock *> active;
    unsigned paths = 0;
    std::function<bool(BasicBlock *, BasicBlock *, Effect)> visit =
        [&](BasicBlock *block, BasicBlock *predecessor, Effect prefix) {
      if (!active.insert(block).second) return false;
      for (Instruction &instruction : *block) {
        auto *call = dyn_cast<CallBase>(&instruction);
        if (!call) continue;
        if (!isa<CallInst>(call)) return false;
        Function *callee = call->getCalledFunction();
        if (!callee) {
          Value *operand = call->getCalledOperand();
          if (!isa<InlineAsm>(operand)) return false;
          continue;
        }
        auto effect = this->function(callee);
        if (!effect) return false;
        prefix = then(prefix, *effect);
      }
      Instruction *terminator = block->getTerminator();
      if (auto *ret = dyn_cast<ReturnInst>(terminator)) {
        Value *value = ret->getReturnValue();
        if (auto *phi = dyn_cast<PHINode>(value)) {
          if (!predecessor || phi->getParent() != block) return false;
          value = nullptr;
          for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i)
            if (phi->getIncomingBlock(i) == predecessor) {
              Value *incoming = phi->getIncomingValue(i);
              if (value && value != incoming) return false;
              value = incoming;
            }
        }
        auto *constant = dyn_cast_or_null<ConstantInt>(value);
        if (!constant || ++paths > 32) return false;
        uint64_t key = constant->getZExtValue();
        auto [where, inserted] = outcomes.emplace(key, prefix);
        if (!inserted) {
          if (where->second.delta != prefix.delta) return false;
          where->second.minimum = std::min(where->second.minimum, prefix.minimum);
        }
      } else {
        if (!isa<BranchInst>(terminator) && !isa<SwitchInst>(terminator))
          return false;
        for (unsigned i = 0; i < terminator->getNumSuccessors(); ++i)
          if (!visit(terminator->getSuccessor(i), block, prefix)) return false;
      }
      active.erase(block);
      return true;
    };
    if (!visit(&function->getEntryBlock(), nullptr, {}) || outcomes.size() != 2)
      return std::nullopt;
    return outcomes;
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
      if (!effect) {
        auto outcomes = effects.returns(call->getCalledFunction());
        if (!outcomes || call->getType() != call->getCalledFunction()->getReturnType())
          continue;
        int incoming = 0;
        for (auto &[value, result] : *outcomes)
          incoming = std::max(incoming, -result.minimum);
        std::optional<uint64_t> needsEnable;
        bool valid = true;
        for (auto &[value, result] : *outcomes) {
          int outgoing = incoming + result.delta;
          if (outgoing < 0 || outgoing > 1 ||
              (outgoing && needsEnable)) valid = false;
          if (outgoing) needsEnable = value;
        }
        if (!valid || !needsEnable) continue;
        IRBuilder<> before(call), after(call->getNextNode());
        before.SetCurrentDebugLocation(call->getDebugLoc());
        after.SetCurrentDebugLocation(call->getDebugLoc());
        for (int i = 0; i < incoming; ++i)
          before.CreateCall(preempt(module, "bpf_preempt_disable"));
        Instruction *continueAt = call->getNextNode();
        Value *selected = after.CreateICmpEQ(
            call, ConstantInt::get(call->getType(), *needsEnable));
        Instruction *thenTerm = SplitBlockAndInsertIfThen(
            selected, continueAt, false);
        IRBuilder<> enabled(thenTerm);
        enabled.SetCurrentDebugLocation(call->getDebugLoc());
        enabled.CreateCall(preempt(module, "bpf_preempt_enable"));
        errs() << "entry_context conditional target="
               << call->getCalledFunction()->getName() << '\n';
        ++changed;
        continue;
      }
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
