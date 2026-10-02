// SPDX-License-Identifier: GPL-2.0-only
/* Generate a virtqueue drain callback, registration and teardown route. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <vector>

using namespace llvm;

namespace {
struct Rule {
  std::string callback, registration, removals, workqueue;
  unsigned queueField, lockField, completionField, stopField = 0, workField = 0;
  bool work = false;
};

static std::vector<Rule> readRules() {
  const char *path = std::getenv("EBPFOS_VQ_DRAIN_ROUTE_CONFIG");
  if (!path) report_fatal_error("missing virtqueue drain route config");
  std::ifstream input(path);
  std::vector<Rule> rules;
  std::string line;
  while (std::getline(input, line)) {
    if (line.empty()) continue;
    std::istringstream fields(line);
    Rule rule;
    if (!(fields >> rule.callback >> rule.registration >> rule.removals >>
          rule.queueField >> rule.lockField >> rule.completionField))
      report_fatal_error("invalid virtqueue drain route config");
    std::string mode;
    if (fields >> mode) {
      if (mode != "work" || !(fields >> rule.stopField >> rule.workField >>
                              rule.workqueue))
        report_fatal_error("invalid virtqueue work route config");
      rule.work = true;
    }
    rules.push_back(rule);
  }
  if (rules.empty()) report_fatal_error("empty virtqueue drain route config");
  return rules;
}

static bool offsetIs(const DataLayout &layout, const GEPOperator *gep,
                     uint64_t expected) {
  APInt offset(layout.getIndexSizeInBits(gep->getPointerAddressSpace()), 0);
  return gep->accumulateConstantOffset(layout, offset) &&
         offset.getZExtValue() == expected;
}

struct Route : PassInfoMixin<Route> {
  static bool apply(Module &module, const Rule &rule) {
    Function *native = module.getFunction(rule.callback);
    if (!native || native->isDeclaration())
      return false;
    Function *registration = module.getFunction(rule.registration);
    if (!registration || registration->isDeclaration() ||
        registration->arg_size() < 2)
      report_fatal_error("virtqueue drain registration missing");
    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    Type *i8 = Type::getInt8Ty(context);
    Type *i32 = Type::getInt32Ty(context);
    Type *voidType = Type::getVoidTy(context);
    Function *trampoline = Function::Create(native->getFunctionType(),
        GlobalValue::InternalLinkage,
        "ebpfos_generated_vq_drain_route_" + rule.callback, module);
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
      report_fatal_error("expected one selected callback registration store");

    const DataLayout &layout = module.getDataLayout();
    SmallVector<StoreInst *> queueStores;
    for (Instruction &instruction : instructions(registration)) {
      auto *store = dyn_cast<StoreInst>(&instruction);
      if (!store || !store->getValueOperand()->getType()->isPointerTy())
        continue;
      auto *field = dyn_cast<GEPOperator>(
          store->getPointerOperand()->stripPointerCasts());
      if (!field || !offsetIs(layout, field, rule.queueField) ||
          field->getPointerOperand()->stripPointerCasts() !=
              registration->getArg(1))
        continue;
      queueStores.push_back(store);
    }
    if (queueStores.size() != 1)
      report_fatal_error("expected one selected queue registration store");
    builder.SetInsertPoint(queueStores[0]->getNextNode());
    Value *lock = builder.CreateConstGEP1_64(
        i8, registration->getArg(1), rule.lockField);
    if (rule.work) {
      GlobalVariable *workqueue = module.getGlobalVariable(rule.workqueue);
      if (!workqueue) report_fatal_error("selected workqueue symbol missing");
      FunctionCallee add = module.getOrInsertFunction(
          "ebpfos_restricted_vq_drain_register_work",
          FunctionType::get(voidType,
              {pointer, pointer, pointer, pointer, i32, pointer}, false));
      cast<Function>(add.getCallee())->setDSOLocal(true);
      Value *stop = builder.CreateConstGEP1_64(
          i8, registration->getArg(1), rule.stopField);
      Value *queue = builder.CreateLoad(pointer, workqueue);
      builder.CreateCall(add, {queueStores[0]->getValueOperand(), lock,
                              registration->getArg(0), stop,
                              ConstantInt::get(i32, rule.workField), queue});
    } else {
      FunctionCallee add = module.getOrInsertFunction(
          "ebpfos_restricted_vq_drain_register",
          FunctionType::get(voidType, {pointer, pointer, pointer, i32}, false));
      cast<Function>(add.getCallee())->setDSOLocal(true);
      builder.CreateCall(add, {queueStores[0]->getValueOperand(), lock,
                              registration->getArg(0),
                              ConstantInt::get(i32, rule.completionField)});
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
        report_fatal_error("selected teardown function missing");
      builder.SetInsertPoint(&*function->getEntryBlock().getFirstInsertionPt());
      builder.CreateCall(remove, {function->getArg(0)});
      ++removals;
    }
    errs() << "ebpfos virtqueue drain route: " << rule.callback
           << " callback_stores=" << callbackStores
           << " queue_stores=" << queueStores.size()
           << " teardown=" << removals << "\n";
    return true;
  }

  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    for (const Rule &rule : readRules())
      changed |= apply(module, rule);
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-vq-drain-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
