// SPDX-License-Identifier: GPL-2.0-only
// Analyze compiled component preemption effects; never manufacture a native caller.
#include "../plan/asm_barrier.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Intrinsics.h"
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
// acyclic CFG with one exit delta is supported. This summarizes declared
// preemption calls, not arbitrary writes to the source preemption count or
// hardware context. Unknown calls and machine operations stay unresolved.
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
    if (function->isDeclaration()) {
      // These stock contracts apply only to the primitive declarations.
      // A compiled definition must be examined, even if it shares a name.
      if (function->arg_empty() && function->getReturnType()->isVoidTy() &&
          !function->isVarArg()) {
        if (function->getName() == "bpf_preempt_disable") return Effect{1, 0};
        if (function->getName() == "bpf_preempt_enable") return Effect{-1, -1};
      }
      switch (function->getIntrinsicID()) {
      case Intrinsic::dbg_declare: case Intrinsic::dbg_value:
      case Intrinsic::dbg_label: case Intrinsic::dbg_assign:
      case Intrinsic::lifetime_start: case Intrinsic::lifetime_end:
      case Intrinsic::assume: case Intrinsic::expect:
      case Intrinsic::expect_with_probability:
      case Intrinsic::memcpy: case Intrinsic::memmove: case Intrinsic::memset:
        return Effect{};
      default:
        return std::nullopt;
      }
    }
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
        Function *callee = dyn_cast<Function>(
            call->getCalledOperand()->stripPointerCastsAndAliases());
        if (!callee) {
          // An empty compiler barrier executes no machine instruction.
          // Other assembly, numeric helper IDs and callbacks have no known
          // effect contract in this analysis.
          auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand());
          if (assembly && ebpfos::emptyAssemblyTemplate(assembly->getAsmString())) continue;
          return std::nullopt;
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

struct EntryContext : PassInfoMixin<EntryContext> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Effects effects;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      if (auto effect = effects.function(&function))
        errs() << "declared_preemption " << function.getName()
               << " delta=" << effect->delta << " minimum=" << effect->minimum << '\n';
      else errs() << "declared_preemption " << function.getName() << " unresolved\n";
    }
    return PreservedAnalyses::all();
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
