// SPDX-License-Identifier: GPL-2.0
/* Bind source mutex operations to the arch port's sleepable lock handle. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

using namespace llvm;

namespace {
uint64_t globalKey(StringRef source, StringRef name) {
  uint64_t key = 14695981039346656037ULL;
  for (char byte : (source + ":" + name).str()) {
    key ^= static_cast<unsigned char>(byte);
    key *= 1099511628211ULL;
  }
  return key | (1ULL << 63);
}

class LowerMutex : public PassInfoMixin<LowerMutex> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    LLVMContext &ctx = module.getContext();
    Type *i64 = Type::getInt64Ty(ctx);
    StructType *mutexType = StructType::getTypeByName(ctx, "struct.mutex");
    if (!mutexType) return PreservedAnalyses::all();
    if (mutexType->isOpaque() || mutexType->getNumElements() != 1 ||
        mutexType->getElementType(0) != i64)
      report_fatal_error("BPF arch mutex must contain one 64-bit handle");
    bool changed = false;
    for (GlobalVariable &global : module.globals()) {
      if (global.getValueType() != mutexType || !global.hasInitializer())
        continue;
      if (!global.getInitializer()->isNullValue())
        report_fatal_error("static mutex has an unexpected initializer");
      global.setInitializer(ConstantStruct::get(mutexType,
          ConstantInt::get(i64, globalKey(module.getSourceFileName(),
                                          global.getName()))));
      changed = true;
    }
    Function *lock = module.getFunction("ebpfos_arch_mutex_lock_effect");
    Function *unlock = module.getFunction("ebpfos_arch_mutex_unlock_effect");
    SmallVector<CallInst *, 32> calls;
    for (Function &function : module)
      if (!function.isDeclaration())
        for (Instruction &instruction : instructions(function))
          if (auto *call = dyn_cast<CallInst>(&instruction))
            if (Function *target = call->getCalledFunction())
              if (target->getName() == "mutex_lock" ||
                  target->getName() == "mutex_unlock")
                calls.push_back(call);
    for (CallInst *call : calls) {
      bool acquire = call->getCalledFunction()->getName() == "mutex_lock";
      Function *effect = acquire ? lock : unlock;
      if (!effect || call->arg_size() != 1 ||
          !call->getArgOperand(0)->getType()->isPointerTy())
        report_fatal_error("unsupported BPF arch mutex call");
      IRBuilder<> builder(call);
      Value *field = builder.CreateStructGEP(mutexType,
                                              call->getArgOperand(0), 0);
      Value *key = builder.CreateLoad(i64, field);
      builder.CreateCall(effect, {key});
      call->eraseFromParent();
      changed = true;
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "w-mutex", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineStartEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  passes.addPass(LowerMutex());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "w-mutex") return false;
                  passes.addPass(LowerMutex());
                  return true;
                });
          }};
}
