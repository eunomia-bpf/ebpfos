// SPDX-License-Identifier: GPL-2.0-only
/* Route a registered virtqueue callback through generic work scheduling. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <fstream>
#include <sstream>

using namespace llvm;

namespace {
struct Rule {
  std::string callback, registration, removals;
  std::string workqueue;
  unsigned queueDevice, devicePrivate, ownerQueue, ownerWork;
  bool pmWork = false;
  unsigned ownerDevice = 0, deviceDev = 0, stopLock = 0, stop = 0;
  unsigned wakeLock = 0, wakeMask = 0, processing = 0, maskBit = 0;
};

static Rule readRule() {
  const char *path = std::getenv("EBPFOS_VQ_WORK_ROUTE_CONFIG");
  if (!path) report_fatal_error("missing virtqueue work route config");
  std::ifstream input(path);
  Rule rule;
  if (!(input >> rule.callback >> rule.registration >> rule.removals >>
        rule.queueDevice >> rule.devicePrivate >> rule.ownerQueue >>
        rule.ownerWork >> rule.workqueue))
    report_fatal_error("invalid virtqueue work route config");
  std::string effect;
  if (input >> effect) {
    if (effect != "pm_work" ||
        !(input >> rule.ownerDevice >> rule.deviceDev >> rule.stopLock >>
          rule.stop >> rule.wakeLock >> rule.wakeMask >>
          rule.processing >> rule.maskBit))
      report_fatal_error("invalid virtqueue PM work route config");
    rule.pmWork = true;
  }
  return rule;
}

static bool offsetIs(const DataLayout &layout, const GEPOperator *gep,
                     uint64_t expected) {
  APInt offset(layout.getIndexSizeInBits(gep->getPointerAddressSpace()), 0);
  return gep->accumulateConstantOffset(layout, offset) &&
         offset.getZExtValue() == expected;
}

struct Route : PassInfoMixin<Route> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Rule rule = readRule();
    Function *native = module.getFunction(rule.callback);
    if (!native || native->isDeclaration())
      return PreservedAnalyses::all();
    Function *registration = module.getFunction(rule.registration);
    if (!registration || registration->isDeclaration())
      report_fatal_error("virtqueue work registration missing");
    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    Type *i8 = Type::getInt8Ty(context);
    Type *i32 = Type::getInt32Ty(context);
    Type *i64 = Type::getInt64Ty(context);
    Type *voidType = Type::getVoidTy(context);
    Function *trampoline = Function::Create(native->getFunctionType(),
        GlobalValue::InternalLinkage, "ebpfos_generated_vq_work_route", module);
    trampoline->setAttributes(native->getAttributes());
    trampoline->setCallingConv(native->getCallingConv());
    IRBuilder<> builder(BasicBlock::Create(context, "entry", trampoline));
    Value *vq = trampoline->getArg(0);
    Value *device = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, vq, rule.queueDevice));
    Value *owner = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, device, rule.devicePrivate));
    Value *work = builder.CreateConstGEP1_64(i8, owner, rule.ownerWork);
    GlobalVariable *workqueue = module.getNamedGlobal(rule.workqueue);
    if (!workqueue)
      report_fatal_error("selected workqueue symbol missing");
    Value *wq = builder.CreateLoad(pointer, workqueue);
    if (rule.pmWork) {
      Value *stopLock = builder.CreateConstGEP1_64(i8, owner, rule.stopLock);
      Value *stop = builder.CreateConstGEP1_64(i8, owner, rule.stop);
      Value *wakeLock = builder.CreateConstGEP1_64(i8, owner, rule.wakeLock);
      Value *wakeMask = builder.CreateConstGEP1_64(i8, owner, rule.wakeMask);
      Value *processing = builder.CreateConstGEP1_64(i8, owner, rule.processing);
      Value *dev = builder.CreateConstGEP1_64(i8, device, rule.deviceDev);
      FunctionCallee dispatch = module.getOrInsertFunction(
          "ebpfos_restricted_pm_work", FunctionType::get(voidType,
              {pointer, pointer, pointer, pointer, pointer, pointer,
               pointer, pointer, pointer, pointer, i32}, false));
      cast<Function>(dispatch.getCallee())->setDSOLocal(true);
      builder.CreateCall(dispatch, {vq, native, stopLock, stop, wakeLock,
                                    wakeMask, processing, dev, work, wq,
                                    ConstantInt::get(i32, rule.maskBit)});
    } else {
      FunctionCallee dispatch = module.getOrInsertFunction(
          "ebpfos_restricted_work", FunctionType::get(voidType,
              {pointer, pointer, pointer, pointer, i64}, false));
      cast<Function>(dispatch.getCallee())->setDSOLocal(true);
      builder.CreateCall(dispatch, {vq, native, work, wq,
                                    ConstantInt::get(i64, 0)});
    }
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
      report_fatal_error("selected callback has no registration store");

    const DataLayout &layout = module.getDataLayout();
    SmallVector<StoreInst *> ownerStores;
    for (Instruction &instruction : instructions(registration)) {
      auto *store = dyn_cast<StoreInst>(&instruction);
      if (!store || !store->getValueOperand()->getType()->isPointerTy()) continue;
      auto *field = dyn_cast<GEPOperator>(
          store->getPointerOperand()->stripPointerCasts());
      if (field && offsetIs(layout, field, rule.ownerQueue) &&
          field->getPointerOperand()->stripPointerCasts() ==
              registration->getArg(0))
        ownerStores.push_back(store);
    }
    if (ownerStores.size() != 1)
      report_fatal_error("expected one owner queue registration store");
    FunctionCallee add = module.getOrInsertFunction(
        "ebpfos_restricted_work_register",
        FunctionType::get(voidType, {pointer, pointer}, false));
    cast<Function>(add.getCallee())->setDSOLocal(true);
    builder.SetInsertPoint(ownerStores[0]->getNextNode());
    Value *registeredOwner = registration->getArg(0);
    if (rule.pmWork)
      registeredOwner = builder.CreateLoad(pointer,
          builder.CreateConstGEP1_64(i8, registeredOwner, rule.ownerDevice));
    builder.CreateCall(add, {ownerStores[0]->getValueOperand(),
                             registeredOwner});

    FunctionCallee remove = module.getOrInsertFunction(
        "ebpfos_restricted_work_unregister",
        FunctionType::get(voidType, {pointer}, false));
    cast<Function>(remove.getCallee())->setDSOLocal(true);
    std::stringstream names(rule.removals);
    std::string name;
    unsigned removalCount = 0;
    while (std::getline(names, name, ',')) {
      Function *function = module.getFunction(name);
      if (!function || function->isDeclaration() || function->arg_empty())
        report_fatal_error("selected teardown function missing");
      builder.SetInsertPoint(&*function->getEntryBlock().getFirstInsertionPt());
      builder.CreateCall(remove, {function->getArg(0)});
      ++removalCount;
    }
    errs() << "ebpfos virtqueue work route: " << rule.callback
           << " callback_stores=" << stores << " owner_stores=1"
           << " teardown=" << removalCount << "\n";
    return PreservedAnalyses::none();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-vq-work-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
