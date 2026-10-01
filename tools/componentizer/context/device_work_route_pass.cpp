// SPDX-License-Identifier: GPL-2.0-only
/* Route a registered device callback through generic work scheduling. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>

using namespace llvm;

namespace {
struct Rule {
  std::string callback, driver, probe, removal, features, workqueue;
  unsigned owner, work;
};

static std::vector<Rule> readRules() {
  const char *path = std::getenv("EBPFOS_DEVICE_WORK_ROUTE_CONFIG");
  if (!path) report_fatal_error("missing device work route config");
  std::ifstream input(path);
  std::vector<Rule> rules;
  Rule rule;
  while (input >> rule.callback >> rule.driver >> rule.probe >> rule.removal >>
         rule.features >> rule.owner >> rule.work >> rule.workqueue)
    rules.push_back(rule);
  if (rules.empty() || !input.eof())
    report_fatal_error("invalid device work route config");
  return rules;
}

struct Route : PassInfoMixin<Route> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    for (const Rule &rule : readRules()) {
      Function *native = module.getFunction(rule.callback);
      if (!native || native->isDeclaration())
        continue;
      Function *probe = module.getFunction(rule.probe);
      Function *removal = module.getFunction(rule.removal);
      GlobalVariable *driver = module.getNamedGlobal(rule.driver);
      if (!probe || probe->isDeclaration() || !removal ||
          removal->isDeclaration() || !driver || !driver->hasInitializer())
        report_fatal_error("device work route inputs missing");
      auto *initializer = dyn_cast<ConstantStruct>(driver->getInitializer());
      if (!initializer)
        report_fatal_error("device callback table is not a struct");
      LLVMContext &context = module.getContext();
      Type *pointer = PointerType::getUnqual(context);
      Type *i8 = Type::getInt8Ty(context);
      Type *i64 = Type::getInt64Ty(context);
      Type *voidType = Type::getVoidTy(context);
      Function *trampoline = Function::Create(native->getFunctionType(),
          GlobalValue::InternalLinkage, "ebpfos_generated_device_work_route", module);
      trampoline->setAttributes(native->getAttributes());
      trampoline->setCallingConv(native->getCallingConv());
      IRBuilder<> builder(BasicBlock::Create(context, "entry", trampoline));
      Value *device = trampoline->getArg(0);
      Value *features = ConstantInt::get(i64, 0);
      if (rule.features != "none")
        features = builder.CreateLoad(i64,
            builder.CreateConstGEP1_64(i8, device,
                                       std::stoul(rule.features)));
      Value *owner = builder.CreateLoad(pointer,
          builder.CreateConstGEP1_64(i8, device, rule.owner));
      Value *work = builder.CreateConstGEP1_64(i8, owner, rule.work);
      GlobalVariable *workqueue = module.getNamedGlobal(rule.workqueue);
      if (!workqueue)
        report_fatal_error("selected workqueue symbol missing");
      Value *wq = builder.CreateLoad(pointer, workqueue);
      FunctionCallee dispatch = module.getOrInsertFunction(
          "ebpfos_restricted_work", FunctionType::get(voidType,
              {pointer, pointer, pointer, pointer, i64}, false));
      cast<Function>(dispatch.getCallee())->setDSOLocal(true);
      builder.CreateCall(dispatch, {device, native, work, wq, features});
      builder.CreateRetVoid();

      SmallVector<Constant *> fields;
      unsigned replacements = 0;
      for (Value *value : initializer->operands()) {
        fields.push_back(value == native ? trampoline : cast<Constant>(value));
        replacements += value == native;
      }
      if (replacements != 1)
        report_fatal_error("expected one device callback table slot");
      driver->setInitializer(ConstantStruct::get(
          cast<StructType>(initializer->getType()), fields));

      FunctionCallee add = module.getOrInsertFunction(
          "ebpfos_restricted_work_register",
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
          builder.CreateCall(add, {probe->getArg(0), probe->getArg(0)});
          ++successes;
        }
      }
      if (successes != 1)
        report_fatal_error("expected one successful device probe path");
      FunctionCallee remove = module.getOrInsertFunction(
          "ebpfos_restricted_work_unregister",
          FunctionType::get(voidType, {pointer}, false));
      cast<Function>(remove.getCallee())->setDSOLocal(true);
      builder.SetInsertPoint(&*removal->getEntryBlock().getFirstInsertionPt());
      builder.CreateCall(remove, {removal->getArg(0)});
      errs() << "ebpfos device work route: " << rule.callback
             << " callback_slots=1 probe_paths=1 teardown=1\n";
      changed = true;
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-device-work-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
