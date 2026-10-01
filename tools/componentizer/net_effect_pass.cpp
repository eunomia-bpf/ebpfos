// SPDX-License-Identifier: GPL-2.0
/* Lower network API calls in a selected ops method to typed L1 effects. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

#include <cstdlib>
#include <vector>

using namespace llvm;

namespace {
class NetEffects : public PassInfoMixin<NetEffects> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *name = std::getenv("EBPFOS_NET_ENTRY");
    if (!name) report_fatal_error("EBPFOS_NET_ENTRY is required");
    Function *entry = module.getFunction(name);
    if (!entry || entry->isDeclaration() || entry->arg_size() != 2)
      report_fatal_error("selected net_device_ops method is missing");
    entry->setLinkage(GlobalValue::ExternalLinkage);
    entry->removeFnAttr(Attribute::OptimizeNone);
    entry->removeFnAttr(Attribute::NoInline);
    entry->addFnAttr(Attribute::AlwaysInline);
    LLVMContext &context = module.getContext();
    Type *i32 = Type::getInt32Ty(context);
    Type *i64 = Type::getInt64Ty(context);
    FunctionCallee length = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_skb_len", i64, i64);
    FunctionCallee stats = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_lstats_add", i32, i64, i32);
    FunctionCallee timestamp = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_tx_timestamp", i32, i64);
    FunctionCallee consume = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_consume_skb", i32, i64);
    for (FunctionCallee effect : {length, stats, timestamp, consume})
      cast<Function>(effect.getCallee())->setSection(".ksyms");

    std::vector<Instruction *> erase;
    unsigned loweredLength = 0, loweredStats = 0;
    unsigned loweredTimestamp = 0, loweredConsume = 0;
    Value *handle = nullptr;
    for (Instruction &instruction : instructions(*entry)) {
      IRBuilder<> builder(&instruction);
      if (!handle)
        handle = builder.CreatePtrToInt(entry->getArg(0), i64);
      if (auto *load = dyn_cast<LoadInst>(&instruction)) {
        auto *gep = dyn_cast<GetElementPtrInst>(load->getPointerOperand());
        if (!gep) continue;
        auto *record = dyn_cast<StructType>(gep->getSourceElementType());
        if (!record || !record->hasName() ||
            record->getName() != "struct.sk_buff" ||
            gep->getNumIndices() != 2 ||
            !isa<ConstantInt>(gep->getOperand(2)) ||
            cast<ConstantInt>(gep->getOperand(2))->getZExtValue() != 5)
          continue;
        Value *value = builder.CreateCall(length, {handle});
        load->replaceAllUsesWith(builder.CreateTrunc(value, load->getType()));
        erase.push_back(load);
        ++loweredLength;
      } else if (auto *call = dyn_cast<CallInst>(&instruction)) {
        Function *target = call->getCalledFunction();
        if (!target) continue;
        StringRef api = target->getName();
        if (api == "dev_lstats_add" && call->arg_size() == 2) {
          builder.CreateCall(stats, {handle, call->getArgOperand(1)});
          erase.push_back(call);
          ++loweredStats;
        } else if (api == "skb_tx_timestamp" && call->arg_size() == 1) {
          builder.CreateCall(timestamp, {handle});
          erase.push_back(call);
          ++loweredTimestamp;
        } else if (api == "consume_skb" && call->arg_size() == 1) {
          builder.CreateCall(consume, {handle});
          erase.push_back(call);
          ++loweredConsume;
        }
      }
    }
    if (loweredLength != 1 || loweredStats != 1 ||
        loweredTimestamp != 1 || loweredConsume != 1)
      report_fatal_error("unsupported network effect pattern in selected method");
    for (Instruction *instruction : erase) instruction->eraseFromParent();
    return PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-net-effects", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-net-effects") return false;
                  passes.addPass(NetEffects());
                  return true;
                });
          }};
}
