// SPDX-License-Identifier: GPL-2.0
/* Lower network API calls in selected ops methods to typed L1 effects. */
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
    const char *names = std::getenv("EBPFOS_NET_ENTRIES");
    if (!names) report_fatal_error("EBPFOS_NET_ENTRIES is required");
    SmallVector<StringRef, 8> selected;
    StringRef(names).split(selected, ',');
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
    FunctionCallee statsRead = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_lstats_read", i32, i64);
    FunctionCallee carrierSet = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_carrier_set", i32, i64, i32);
    FunctionCallee peerIfindex = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_peer_ifindex", i64, i64);
    FunctionCallee forwardPlain = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_peer_forward_plain", i32, i64);
    FunctionCallee swstats = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_swstats_tx_add", i32, i64, i32, i32);
    FunctionCallee privateAtomic = module.getOrInsertFunction(
        "bpf_ebpfos_effect_net_private_atomic64_add", i32, i64, i32, i64);
    for (FunctionCallee effect : {length, stats, timestamp, consume,
                                  statsRead, carrierSet, peerIfindex,
                                  forwardPlain, swstats, privateAtomic})
      cast<Function>(effect.getCallee())->setSection(".ksyms");

    for (StringRef name : selected) {
    Function *entry = module.getFunction(name);
    if (!entry || entry->isDeclaration() || !entry->arg_size())
      report_fatal_error("selected net_device_ops method is missing");
    entry->setLinkage(GlobalValue::ExternalLinkage);
    entry->removeFnAttr(Attribute::OptimizeNone);
    entry->removeFnAttr(Attribute::NoInline);
    entry->addFnAttr(Attribute::AlwaysInline);
    std::vector<Instruction *> erase;
    Value *handle = nullptr;
    Value *device = name == "veth_xmit" ? entry->getArg(1) : entry->getArg(0);
    for (Instruction &instruction : instructions(*entry)) {
      IRBuilder<> builder(&instruction);
      if (!handle)
        handle = builder.CreatePtrToInt(device, i64);
      if (auto *load = dyn_cast<LoadInst>(&instruction)) {
        auto *gep = dyn_cast<GetElementPtrInst>(load->getPointerOperand());
        if (!gep) continue;
        auto *record = dyn_cast<StructType>(gep->getSourceElementType());
        if (!record || !record->hasName() || gep->getNumIndices() != 2 ||
            !isa<ConstantInt>(gep->getOperand(2)))
          continue;
        unsigned field = cast<ConstantInt>(gep->getOperand(2))->getZExtValue();
        if (record->getName() == "struct.sk_buff" && field == 5) {
          Value *value = builder.CreateCall(length, {handle});
          load->replaceAllUsesWith(builder.CreateTrunc(value, load->getType()));
          erase.push_back(load);
        } else if (record->getName() == "struct.veth_priv" && field == 0) {
          Value *value = builder.CreateCall(peerIfindex, {handle});
          load->replaceAllUsesWith(builder.CreateIntToPtr(value, load->getType()));
          erase.push_back(load);
        } else if (record->getName() == "struct.net_device" && field == 27) {
          Value *value = builder.CreatePtrToInt(gep->getPointerOperand(), i64);
          load->replaceAllUsesWith(builder.CreateTrunc(value, load->getType()));
          erase.push_back(load);
        } else if (name == "veth_xmit" &&
                   record->getName() == "struct.veth_rq" && field == 1) {
          /* The dispatch gate retains the NAPI owner in the native module. */
          load->replaceAllUsesWith(ConstantPointerNull::get(
              cast<PointerType>(load->getType())));
          erase.push_back(load);
        }
      } else if (auto *call = dyn_cast<CallInst>(&instruction)) {
        Function *target = call->getCalledFunction();
        if (!target) continue;
        if (target->isIntrinsic()) continue;
        StringRef api = target->getName();
        if (name == "veth_xmit" &&
            api == "bpf_ebpfos_effect_net_peer_forward_xmit") {
          Value *result = builder.CreateCall(forwardPlain, {handle});
          Value *success = builder.CreateICmpEQ(result, ConstantInt::get(i32, 0));
          call->replaceAllUsesWith(builder.CreateSelect(
              success, ConstantInt::get(i32, 0), ConstantInt::get(i32, 1)));
          erase.push_back(call);
        } else if (api.starts_with("bpf_ebpfos_effect_")) {
          continue;
        } else if (api == "netdev_priv" && call->arg_size() == 1) {
          call->replaceAllUsesWith(call->getArgOperand(0));
          erase.push_back(call);
        } else if (api == "__rcu_read_lock" ||
                   api == "rcu_read_unlock") {
          erase.push_back(call);
        } else if (api == "dev_lstats_add" && call->arg_size() == 2) {
          builder.CreateCall(stats, {handle, call->getArgOperand(1)});
          erase.push_back(call);
        } else if (name == "veth_xmit" &&
                   api == "dev_sw_netstats_tx_add" && call->arg_size() == 3) {
          builder.CreateCall(swstats, {handle, call->getArgOperand(1),
                                       call->getArgOperand(2)});
          erase.push_back(call);
        } else if (name == "veth_xmit" && api == "arch_atomic64_add" &&
                   call->arg_size() == 2) {
          StructType *priv = StructType::getTypeByName(context, "struct.veth_priv");
          if (!priv) report_fatal_error("veth private layout missing");
          uint64_t offset = module.getDataLayout().getStructLayout(priv)->getElementOffset(1);
          builder.CreateCall(privateAtomic,
              {handle, ConstantInt::get(i32, offset), call->getArgOperand(0)});
          erase.push_back(call);
        } else if (name == "veth_xmit" &&
                   (api == "kasan_check_write" || api == "kcsan_check_access")) {
          if (!call->use_empty())
            report_fatal_error("foreign access instrumentation has users");
          erase.push_back(call);
        } else if (api == "skb_tx_timestamp" && call->arg_size() == 1) {
          builder.CreateCall(timestamp, {handle});
          erase.push_back(call);
        } else if (api == "consume_skb" && call->arg_size() == 1) {
          builder.CreateCall(consume, {handle});
          erase.push_back(call);
        } else if ((api == "kfree_skb" ||
                    api == "dev_kfree_skb_any") && call->arg_size() == 1) {
          builder.CreateCall(consume, {handle});
          erase.push_back(call);
        } else if (api == "dev_lstats_read" && call->arg_size() == 3) {
          builder.CreateCall(statsRead, {handle});
          erase.push_back(call);
        } else if ((api == "netif_carrier_on" ||
                    api == "netif_carrier_off") && call->arg_size() == 1) {
          builder.CreateCall(carrierSet,
              {handle, ConstantInt::get(i32, api == "netif_carrier_on")});
          erase.push_back(call);
        } else if (name == "veth_xmit") {
          /* Specialization and ordinary DCE remove advanced-path calls. */
          continue;
        } else {
          report_fatal_error("unlowered kernel call in selected net method: " +
                             api);
        }
      }
    }
    for (Instruction *instruction : erase) instruction->eraseFromParent();
    }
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
