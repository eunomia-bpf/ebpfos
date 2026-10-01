// SPDX-License-Identifier: GPL-2.0-only
/* Route a virtqueue callback through a generic event effect. */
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
  std::string callback, lookup;
  unsigned vdev, privateData, waitqueue;
};

static bool readRule(Rule &rule) {
  const char *path = std::getenv("EBPFOS_RESTRICTED_VQ_ROUTE_CONFIG");
  if (!path) return false;
  std::ifstream input(path);
  if (!(input >> rule.callback >> rule.lookup >> rule.vdev >>
        rule.privateData >> rule.waitqueue))
    report_fatal_error("invalid virtqueue route config");
  return true;
}

struct PreserveLookup : PassInfoMixin<PreserveLookup> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Rule rule;
    if (!readRule(rule)) return PreservedAnalyses::all();
    Function *lookup = module.getFunction(rule.lookup);
    if (!lookup || lookup->isDeclaration()) return PreservedAnalyses::all();
    lookup->removeFnAttr(Attribute::AlwaysInline);
    lookup->addFnAttr(Attribute::NoInline);
    return PreservedAnalyses::none();
  }
};

struct Route : PassInfoMixin<Route> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Rule rule;
    if (!readRule(rule)) return PreservedAnalyses::all();
    Function *native = module.getFunction(rule.callback);
    if (!native || native->isDeclaration()) return PreservedAnalyses::all();
    Function *lookup = module.getFunction(rule.lookup);
    if (!lookup || lookup->isDeclaration())
      report_fatal_error("selected virtqueue lookup missing");
    SmallVector<StoreInst *> registrations;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *store = dyn_cast<StoreInst>(&instruction);
        if (store && store->getValueOperand() == native)
          registrations.push_back(store);
      }
    if (registrations.empty())
      report_fatal_error("selected virtqueue callback has no registration store");

    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    Type *i8 = Type::getInt8Ty(context);
    Type *i32 = Type::getInt32Ty(context);
    Function *adapter = Function::Create(FunctionType::get(i32, {i32, pointer}, false),
        GlobalValue::InternalLinkage, "ebpfos_generated_vq_native_adapter", module);
    adapter->setAttributes(native->getAttributes());
    adapter->setCallingConv(native->getCallingConv());
    IRBuilder<> bridge(BasicBlock::Create(context, "entry", adapter));
    bridge.CreateCall(native, {adapter->getArg(1)});
    bridge.CreateRet(ConstantInt::get(i32, 1));

    Function *trampoline = Function::Create(native->getFunctionType(),
        GlobalValue::InternalLinkage, "ebpfos_generated_vq_route", module);
    trampoline->setAttributes(native->getAttributes());
    trampoline->setCallingConv(native->getCallingConv());
    BasicBlock *entry = BasicBlock::Create(context, "entry", trampoline);
    BasicBlock *fallback = BasicBlock::Create(context, "fallback", trampoline);
    BasicBlock *component = BasicBlock::Create(context, "component", trampoline);
    IRBuilder<> builder(entry);
    Value *vq = trampoline->getArg(0);
    Value *vdev = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, vq, rule.vdev));
    Value *portdev = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, vdev, rule.privateData));
    CallInst *port = builder.CreateCall(lookup, {portdev, vq});
    port->setCallingConv(lookup->getCallingConv());
    builder.CreateCondBr(builder.CreateIsNull(port), fallback, component);

    builder.SetInsertPoint(fallback);
    builder.CreateCall(native, {vq});
    builder.CreateRetVoid();

    builder.SetInsertPoint(component);
    Value *waitqueue = builder.CreateConstGEP1_64(i8, port, rule.waitqueue);
    FunctionCallee dispatch = module.getOrInsertFunction(
        "ebpfos_restricted_irq_event", FunctionType::get(i32,
            {i32, pointer, pointer, pointer, pointer, pointer, pointer,
             pointer, pointer, i32, i32, i32, i32, i32}, false));
    cast<Function>(dispatch.getCallee())->setDSOLocal(true);
    Value *null = ConstantPointerNull::get(cast<PointerType>(pointer));
    Value *zero = ConstantInt::get(i32, 0);
    builder.CreateCall(dispatch, {zero, vq, port, adapter, null, null,
                                  waitqueue, null, null, zero, zero, zero,
                                  zero, zero});
    builder.CreateRetVoid();
    for (StoreInst *store : registrations)
      store->setOperand(0, trampoline);
    errs() << "ebpfos restricted virtqueue route: " << rule.callback
           << " registrations=" << registrations.size() << "\n";
    return PreservedAnalyses::none();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-restricted-vq-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineStartEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(PreserveLookup());
            });
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
