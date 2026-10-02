// SPDX-License-Identifier: GPL-2.0-only
/* Generate a request-drain route from a virtqueue array registration. */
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
  std::string callback, registration, removals, elementType;
  unsigned deviceField, queueField, lockField;
};

static Rule readRule() {
  const char *path = std::getenv("EBPFOS_VQ_REQUEST_DRAIN_ROUTE_CONFIG");
  if (!path) report_fatal_error("missing request-drain route config");
  std::ifstream input(path);
  Rule rule;
  if (!(input >> rule.callback >> rule.registration >> rule.removals >>
        rule.elementType >> rule.deviceField >> rule.queueField >>
        rule.lockField))
    report_fatal_error("invalid request-drain route config");
  return rule;
}

struct Route : PassInfoMixin<Route> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Rule rule = readRule();
    Function *native = module.getFunction(rule.callback);
    if (!native || native->isDeclaration())
      return PreservedAnalyses::all();
    Function *registration = module.getFunction(rule.registration);
    if (!registration || registration->isDeclaration() ||
        registration->arg_empty())
      report_fatal_error("request-drain registration missing");
    if (rule.queueField)
      report_fatal_error("request-drain queue field must start its element");
    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    Type *i8 = Type::getInt8Ty(context);
    Type *voidType = Type::getVoidTy(context);
    Function *trampoline = Function::Create(native->getFunctionType(),
        GlobalValue::InternalLinkage,
        "ebpfos_generated_vq_request_drain_route", module);
    trampoline->setAttributes(native->getAttributes());
    trampoline->setCallingConv(native->getCallingConv());
    IRBuilder<> builder(BasicBlock::Create(context, "entry", trampoline));
    FunctionCallee dispatch = module.getOrInsertFunction(
        "ebpfos_restricted_vq_drain",
        FunctionType::get(voidType, {pointer, pointer}, false));
    cast<Function>(dispatch.getCallee())->setDSOLocal(true);
    builder.CreateCall(dispatch, {trampoline->getArg(0), native});
    builder.CreateRetVoid();

    unsigned callbackStores = 0;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *store = dyn_cast<StoreInst>(&instruction);
        if (store && store->getValueOperand() == native) {
          store->setOperand(0, trampoline);
          ++callbackStores;
        }
      }
    if (callbackStores != 1)
      report_fatal_error("expected one request callback registration store");

    SmallVector<StoreInst *> queueStores;
    for (Instruction &instruction : instructions(registration)) {
      auto *store = dyn_cast<StoreInst>(&instruction);
      if (!store || !store->getValueOperand()->getType()->isPointerTy())
        continue;
      auto *field = dyn_cast<GEPOperator>(
          store->getPointerOperand()->stripPointerCasts());
      if (!field || !field->getSourceElementType()->isStructTy())
        continue;
      auto *type = cast<StructType>(field->getSourceElementType());
      if (!type->hasName() || type->getName() != "struct." + rule.elementType)
        continue;
      if (field->getNumIndices() != 1)
        continue;
      queueStores.push_back(store);
    }
    if (queueStores.empty())
      report_fatal_error("selected virtqueue array stores missing");
    FunctionCallee add = module.getOrInsertFunction(
        "ebpfos_restricted_vq_drain_register_block",
        FunctionType::get(voidType, {pointer, pointer, pointer}, false));
    cast<Function>(add.getCallee())->setDSOLocal(true);
    for (StoreInst *store : queueStores) {
      builder.SetInsertPoint(store->getNextNode());
      Value *lock = builder.CreateConstGEP1_64(
          i8, store->getPointerOperand(), rule.lockField);
      Value *deviceField = builder.CreateConstGEP1_64(
          i8, registration->getArg(0), rule.deviceField);
      Value *device = builder.CreateLoad(pointer, deviceField);
      builder.CreateCall(add, {store->getValueOperand(), lock, device});
    }

    FunctionCallee remove = module.getOrInsertFunction(
        "ebpfos_restricted_vq_drain_unregister",
        FunctionType::get(voidType, {pointer}, false));
    cast<Function>(remove.getCallee())->setDSOLocal(true);
    std::stringstream names(rule.removals);
    std::string name;
    unsigned removals = 0;
    while (std::getline(names, name, ',')) {
      Function *function = module.getFunction(name);
      if (!function || function->isDeclaration() || function->arg_empty())
        report_fatal_error("selected request-drain teardown missing");
      builder.SetInsertPoint(&*function->getEntryBlock().getFirstInsertionPt());
      builder.CreateCall(remove, {function->getArg(0)});
      ++removals;
    }
    errs() << "ebpfos request drain route: " << rule.callback
           << " callback_stores=" << callbackStores
           << " queue_stores=" << queueStores.size()
           << " teardown=" << removals << "\n";
    return PreservedAnalyses::none();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-vq-request-drain-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
