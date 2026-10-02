// SPDX-License-Identifier: GPL-2.0-only
// Pack direct internal calls above BPF's five-register ABI into an IR frame.
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

namespace {
struct CallAbiPack : PassInfoMixin<CallAbiPack> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<Function *> targets;
    for (Function &function : module) {
      if (function.isDeclaration() || !function.hasLocalLinkage() ||
          function.isVarArg() || function.arg_size() <= 5 ||
          function.getReturnType()->isAggregateType())
        continue;
      bool directOnly = !function.use_empty();
      for (Use &use : function.uses()) {
        auto *call = dyn_cast<CallInst>(use.getUser());
        if (!call || call->getCalledOperand() != &function ||
            call->isMustTailCall() || call->arg_size() != function.arg_size()) {
          directOnly = false;
          break;
        }
      }
      for (unsigned i = 0; i < function.arg_size(); i++)
        if ((!function.getArg(i)->getType()->isIntegerTy() &&
             !function.getArg(i)->getType()->isPointerTy()) ||
            function.hasParamAttribute(i, Attribute::ByVal) ||
            function.hasParamAttribute(i, Attribute::ByRef) ||
            function.hasParamAttribute(i, Attribute::StructRet) ||
            function.hasParamAttribute(i, Attribute::InAlloca) ||
            function.hasParamAttribute(i, Attribute::Preallocated) ||
            function.hasParamAttribute(i, Attribute::InReg) ||
            function.hasParamAttribute(i, Attribute::Nest) ||
            function.hasParamAttribute(i, Attribute::SwiftSelf) ||
            function.hasParamAttribute(i, Attribute::SwiftError))
          directOnly = false;
      if (directOnly)
        targets.push_back(&function);
    }
    unsigned packed = 0, rewritten = 0;
    for (Function *old : targets) {
      SmallVector<Type *> fields;
      for (Argument &arg : old->args())
        fields.push_back(arg.getType());
      auto *frameType = StructType::create(module.getContext(), fields,
                                            ("p.callframe." + old->getName()).str());
      auto *newType = FunctionType::get(old->getReturnType(),
                                        {PointerType::get(module.getContext(), 0)}, false);
      Function *replacement = Function::Create(newType, old->getLinkage(),
                                                (old->getName() + ".frame").str(), module);
      replacement->setCallingConv(old->getCallingConv());
      replacement->splice(replacement->begin(), old);
      IRBuilder<> entry(&*replacement->getEntryBlock().getFirstInsertionPt());
      unsigned index = 0;
      for (Argument &arg : old->args()) {
        Value *slot = entry.CreateStructGEP(frameType, replacement->getArg(0), index++);
        Value *value = entry.CreateLoad(arg.getType(), slot);
        arg.replaceAllUsesWith(value);
      }
      SmallVector<CallInst *> calls;
      for (Use &use : old->uses())
        calls.push_back(cast<CallInst>(use.getUser()));
      for (CallInst *call : calls) {
        Function *caller = call->getFunction();
        IRBuilder<> allocas(&*caller->getEntryBlock().getFirstInsertionPt());
        Value *frame = allocas.CreateAlloca(frameType);
        IRBuilder<> builder(call);
        for (unsigned i = 0; i < fields.size(); i++)
          builder.CreateStore(call->getArgOperand(i),
                              builder.CreateStructGEP(frameType, frame, i));
        CallInst *packedCall = builder.CreateCall(replacement, {frame});
        packedCall->setCallingConv(replacement->getCallingConv());
        packedCall->setDebugLoc(call->getDebugLoc());
        if (!call->getType()->isVoidTy())
          call->replaceAllUsesWith(packedCall);
        call->eraseFromParent();
        rewritten++;
      }
      old->eraseFromParent();
      packed++;
    }
    errs() << "P_CALL_ABI_PACK functions=" << packed << " calls=" << rewritten << '\n';
    return packed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "p-call-abi-pack", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "p-call-abi-pack")
                    return false;
                  manager.addPass(CallAbiPack());
                  return true;
                });
          }};
}
