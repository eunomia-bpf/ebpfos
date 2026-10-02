// SPDX-License-Identifier: GPL-2.0
// Lower foreign iterator, user-memory and scheduler imports to scoped L1 effects.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

#include <cstdlib>
#include <map>
#include <set>
#include <vector>

using namespace llvm;

namespace {
class IteratorEffects : public PassInfoMixin<IteratorEffects> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *entryNames = std::getenv("EBPFOS_EFFECT_ENTRIES");
    if (!entryNames) report_fatal_error("EBPFOS_EFFECT_ENTRIES is required");
    std::set<Function *> closure;
    SmallVector<Function *, 16> pending;
    SmallVector<StringRef, 16> names;
    StringRef(entryNames).split(names, ',', -1, false);
    for (StringRef name : names) {
      Function *entry = module.getFunction(name.trim());
      if (!entry || entry->isDeclaration())
        report_fatal_error("selected source entry is missing");
      pending.push_back(entry);
    }
    while (!pending.empty()) {
      Function *function = pending.pop_back_val();
      if (!closure.insert(function).second) continue;
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction))
          if (Function *target = call->getCalledFunction())
            if (!target->isDeclaration()) pending.push_back(target);
    }
    for (Function *function : closure) {
      function->removeFnAttr(Attribute::OptimizeNone);
      function->removeFnAttr(Attribute::NoInline);
      function->addFnAttr(Attribute::AlwaysInline);
    }

    LLVMContext &context = module.getContext();
    Type *i32 = Type::getInt32Ty(context);
    Type *i64 = Type::getInt64Ty(context);
    Type *voidType = Type::getVoidTy(context);
    FunctionCallee current = module.getOrInsertFunction(
        "bpf_ebpfos_effect_current_handle", i64);
    cast<Function>(current.getCallee())->setSection(".ksyms");
    struct Import { StringRef source; StringRef effect; Type *result; };
    Import imports[] = {
      {"signal_pending", "bpf_ebpfos_effect_signal_pending", i32},
      {"__cond_resched", "bpf_ebpfos_effect_cond_resched", i32},
      {"_cond_resched", "bpf_ebpfos_effect_cond_resched", i32},
    };
    std::vector<CallInst *> erase;
    std::map<Function *, AllocaInst *> clearBudgets;
    unsigned lowered = 0;
    for (Function *function : closure) {
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallInst>(&instruction);
        if (!call || !call->getCalledFunction()) continue;
        StringRef name = call->getCalledFunction()->getName();
        IRBuilder<> builder(call);
        if (name == "iov_iter_count") {
          Value *remaining = builder.CreateLoad(i64, call->getArgOperand(0));
          call->replaceAllUsesWith(remaining);
          erase.push_back(call);
          ++lowered;
          continue;
        }
        if (name == "ebpfos_clear_user") {
          AllocaInst *budget = clearBudgets[function];
          if (!budget) {
            IRBuilder<> entry(&*function->getEntryBlock().getFirstInsertionPt());
            budget = entry.CreateAlloca(i64, nullptr, "user.clear.budget");
            // Match the 64 KiB file-frame quantum (16 page effects).
            entry.CreateStore(ConstantInt::get(i64, 16), budget);
            clearBudgets[function] = budget;
          }
          Value *left = builder.CreateLoad(i64, budget);
          Value *active = builder.CreateICmpNE(left, ConstantInt::get(i64, 0));
          builder.CreateStore(builder.CreateSelect(active,
              builder.CreateSub(left, ConstantInt::get(i64, 1)), left), budget);
          Value *requested = call->getArgOperand(1);
          Value *length = builder.CreateSelect(active, requested,
                                                ConstantInt::get(i64, 0));
          FunctionCallee effect = module.getOrInsertFunction(
              "bpf_ebpfos_effect_clear_user", i64, i64, i64, i64);
          cast<Function>(effect.getCallee())->setSection(".ksyms");
          Value *handle = builder.CreateCall(current);
          Value *address = builder.CreatePtrToInt(call->getArgOperand(0), i64);
          Value *result = builder.CreateCall(effect, {handle, address, length});
          call->replaceAllUsesWith(builder.CreateSelect(active, result, requested));
          erase.push_back(call);
          ++lowered;
          continue;
        }
        if (name == "iov_iter_advance" || name == "iov_iter_zero") {
          bool zero = name == "iov_iter_zero";
          Value *iter = call->getArgOperand(zero ? 1 : 0);
          Value *count = call->getArgOperand(zero ? 0 : 1);
          Value *handle = builder.CreateCall(current);
          FunctionCallee effect = module.getOrInsertFunction(
              zero ? "bpf_ebpfos_effect_iter_zero" :
                     "bpf_ebpfos_effect_iter_advance",
              zero ? i64 : voidType, i64, i64);
          cast<Function>(effect.getCallee())->setSection(".ksyms");
          CallInst *replacement = builder.CreateCall(effect, {handle, count});
          Value *remaining = builder.CreateLoad(i64, iter);
          Value *advanced = zero ? static_cast<Value *>(replacement) : count;
          Value *bounded = builder.CreateBinaryIntrinsic(Intrinsic::umin,
                                                         advanced, remaining);
          Value *next = builder.CreateSub(remaining, bounded);
          if (zero) {
            // A read may return short after a finite quantum of effect calls.
            // Keep the consumed bytes exact; the native route checks them.
            Value *stepsPtr = builder.CreateInBoundsGEP(
                i64, iter, ConstantInt::get(i64, 1));
            Value *steps = builder.CreateLoad(i64, stepsPtr);
            Value *more = builder.CreateICmpUGT(steps,
                                                ConstantInt::get(i64, 1));
            Value *progress = builder.CreateICmpNE(replacement,
                                                   ConstantInt::get(i64, 0));
            builder.CreateStore(builder.CreateSelect(more,
                builder.CreateSub(steps, ConstantInt::get(i64, 1)),
                ConstantInt::get(i64, 0)), stepsPtr);
            Value *stop = builder.CreateAnd(builder.CreateNot(more), progress);
            next = builder.CreateSelect(stop, ConstantInt::get(i64, 0), next);
          }
          builder.CreateStore(next, iter);
          if (zero) call->replaceAllUsesWith(replacement);
          erase.push_back(call);
          ++lowered;
          continue;
        }
        if (name == "__might_resched") {
          // The sleepable provider entry already enforces this debug precondition.
          erase.push_back(call);
          ++lowered;
          continue;
        }
        if (name == "ebpfos_thread_info") {
          StructType *record = StructType::getTypeByName(context,
                                                         "struct.thread_info");
          if (!record || record->isOpaque() || record->getNumElements() < 1 ||
              record->getElementType(0) != i64)
            report_fatal_error("thread_info arch layout is unsupported");
          IRBuilder<> entry(&*function->getEntryBlock().getFirstInsertionPt());
          Value *snapshot = entry.CreateAlloca(record, nullptr, "task.snapshot");
          builder.CreateStore(Constant::getNullValue(record), snapshot);
          FunctionCallee effect = module.getOrInsertFunction(
              "bpf_ebpfos_effect_task_flags", i64, i64);
          cast<Function>(effect.getCallee())->setSection(".ksyms");
          Value *handle = builder.CreateCall(current);
          Value *flags = builder.CreateCall(effect, {handle});
          builder.CreateStore(flags, builder.CreateStructGEP(record, snapshot, 0));
          call->replaceAllUsesWith(snapshot);
          erase.push_back(call);
          ++lowered;
          continue;
        }
        for (const Import &item : imports) {
          if (name != item.source) continue;
          Value *handle = builder.CreateCall(current);
          FunctionCallee effect = module.getOrInsertFunction(
              item.effect, FunctionType::get(item.result, {i64}, false));
          cast<Function>(effect.getCallee())->setSection(".ksyms");
          CallInst *replacement = builder.CreateCall(effect, {handle});
          if (!call->getType()->isVoidTy())
            call->replaceAllUsesWith(replacement);
          erase.push_back(call);
          ++lowered;
          break;
        }
      }
    }
    for (CallInst *call : erase) call->eraseFromParent();
    for (Function *function : closure) {
      std::vector<CallInst *> dead;
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction))
          if (call->getCalledFunction() &&
              call->getCalledFunction()->getName() == "ebpfos_current_task" &&
              call->use_empty()) dead.push_back(call);
      for (CallInst *call : dead) call->eraseFromParent();
    }
    errs() << "ebpfos iterator effects: lowered " << lowered << " imports\n";
    return lowered ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-iterator-effects", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-iterator-effects") return false;
                  passes.addPass(IteratorEffects());
                  return true;
                });
          }};
}
