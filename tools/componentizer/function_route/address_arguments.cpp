// SPDX-License-Identifier: GPL-2.0-only
// Find pointer arguments used as addresses, never as memory or escaped pointers.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

static bool addressOnly(Argument &argument) {
  SmallVector<Value *> pending{&argument};
  SmallPtrSet<Value *, 32> seen;
  bool used = false;
  while (!pending.empty()) {
    Value *value = pending.pop_back_val();
    if (!seen.insert(value).second) continue;
    for (User *user : value->users()) {
      if (isa<DbgInfoIntrinsic>(user)) continue;
      used = true;
      auto *instruction = dyn_cast<Instruction>(user);
      if (!instruction) return false;
      if (value->getType()->isPointerTy()) {
        if (isa<GetElementPtrInst>(instruction) || isa<PtrToIntInst>(instruction) ||
            isa<BitCastInst>(instruction) || isa<PHINode>(instruction) ||
            isa<SelectInst>(instruction) || isa<FreezeInst>(instruction) ||
            isa<ICmpInst>(instruction)) {
          pending.push_back(instruction);
          continue;
        }
        return false;
      }
      // Follow address bits too: ptrtoint followed by inttoptr and a load
      // must not be classified as an address-only argument.
      if (isa<BranchInst>(instruction) || isa<SwitchInst>(instruction)) continue;
      if (isa<ReturnInst>(instruction) && value->getType()->isIntegerTy()) continue;
      if (instruction->getType()->isIntegerTy() &&
          (isa<BinaryOperator>(instruction) || isa<ICmpInst>(instruction) ||
           isa<CastInst>(instruction) || isa<PHINode>(instruction) ||
           isa<SelectInst>(instruction) || isa<FreezeInst>(instruction))) {
        pending.push_back(instruction);
        continue;
      }
      auto *intrinsic = dyn_cast<IntrinsicInst>(instruction);
      if (intrinsic && intrinsic->doesNotAccessMemory() &&
          !intrinsic->mayHaveSideEffects() && intrinsic->getType()->isIntegerTy()) {
        pending.push_back(instruction);
        continue;
      }
      return false;
    }
  }
  return used;
}

struct AddressArguments : PassInfoMixin<AddressArguments> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    json::Object result;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      json::Array arguments;
      for (Argument &argument : function.args())
        if (argument.getType()->isPointerTy() && addressOnly(argument))
          arguments.push_back(argument.getArgNo());
      if (!arguments.empty()) result[function.getName()] = std::move(arguments);
    }
    outs() << json::Value(std::move(result)) << '\n';
    return PreservedAnalyses::all();
  }
};

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-route-address-arguments", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback(
        [](StringRef name, ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-route-address-arguments") return false;
          passes.addPass(AddressArguments());
          return true;
        });
    }};
}
