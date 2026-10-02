// SPDX-License-Identifier: GPL-2.0-only
/* Route a device-owned virtqueue wake callback through the generic IRQ effect. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <fstream>

using namespace llvm;

namespace {
struct Rule {
  std::string callback, probe, removal;
  unsigned vdev, privateData, waitqueue;
};

struct Route : PassInfoMixin<Route> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_VQ_WAKE_ROUTE_CONFIG");
    if (!path) report_fatal_error("missing virtqueue wake route config");
    std::ifstream input(path);
    Rule rule;
    if (!(input >> rule.callback >> rule.probe >> rule.removal >>
          rule.vdev >> rule.privateData >> rule.waitqueue))
      report_fatal_error("invalid virtqueue wake route config");
    Function *native = module.getFunction(rule.callback);
    if (!native || native->isDeclaration())
      return PreservedAnalyses::all();
    Function *probe = module.getFunction(rule.probe);
    Function *removal = module.getFunction(rule.removal);
    if (!probe || probe->isDeclaration() || !removal ||
        removal->isDeclaration())
      report_fatal_error("virtqueue wake lifecycle missing");

    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    Type *i8 = Type::getInt8Ty(context);
    Type *voidType = Type::getVoidTy(context);
    Function *trampoline = Function::Create(native->getFunctionType(),
        GlobalValue::InternalLinkage, "ebpfos_generated_vq_wake_route", module);
    trampoline->setAttributes(native->getAttributes());
    trampoline->setCallingConv(native->getCallingConv());
    IRBuilder<> builder(BasicBlock::Create(context, "entry", trampoline));
    Value *vq = trampoline->getArg(0);
    Value *device = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, vq, rule.vdev));
    Value *owner = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, device, rule.privateData));
    Value *waitqueue = builder.CreateConstGEP1_64(i8, owner, rule.waitqueue);
    FunctionCallee dispatch = module.getOrInsertFunction(
        "ebpfos_restricted_irq_wake", FunctionType::get(voidType,
            {pointer, pointer, pointer, pointer}, false));
    cast<Function>(dispatch.getCallee())->setDSOLocal(true);
    builder.CreateCall(dispatch, {vq, owner, native, waitqueue});
    builder.CreateRetVoid();

    unsigned stores = 0;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *store = dyn_cast<StoreInst>(&instruction);
        if (store && store->getValueOperand() == native) {
          store->setOperand(0, trampoline);
          ++stores;
        }
      }
    if (!stores)
      report_fatal_error("selected virtqueue wake callback has no registration");

    FunctionCallee add = module.getOrInsertFunction(
        "ebpfos_restricted_irq_event_register",
        FunctionType::get(voidType, {pointer, pointer}, false));
    cast<Function>(add.getCallee())->setDSOLocal(true);
    unsigned successes = 0;
    for (BasicBlock &block : *probe) {
      auto *ret = dyn_cast<ReturnInst>(block.getTerminator());
      if (!ret) continue;
      auto *phi = dyn_cast<PHINode>(ret->getReturnValue());
      if (!phi) continue;
      for (unsigned i = 0; i < phi->getNumIncomingValues(); i++) {
        auto *value = dyn_cast<ConstantInt>(phi->getIncomingValue(i));
        if (!value || !value->isZero()) continue;
        BasicBlock *predecessor = phi->getIncomingBlock(i);
        builder.SetInsertPoint(predecessor->getTerminator());
        Value *deviceArg = probe->getArg(0);
        Value *privatePtr = builder.CreateConstGEP1_64(
            i8, deviceArg, rule.privateData);
        Value *privateData = builder.CreateLoad(pointer, privatePtr);
        builder.CreateCall(add, {privateData, deviceArg});
        ++successes;
      }
    }
    if (!successes)
      report_fatal_error("selected virtqueue wake probe has no success path");
    FunctionCallee remove = module.getOrInsertFunction(
        "ebpfos_restricted_irq_event_unregister",
        FunctionType::get(voidType, {pointer}, false));
    cast<Function>(remove.getCallee())->setDSOLocal(true);
    builder.SetInsertPoint(&*removal->getEntryBlock().getFirstInsertionPt());
    builder.CreateCall(remove, {removal->getArg(0)});
    errs() << "ebpfos virtqueue wake route: " << rule.callback
           << " callback_stores=" << stores
           << " probe_paths=" << successes << " teardown=1\n";
    return PreservedAnalyses::none();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-vq-wake-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
