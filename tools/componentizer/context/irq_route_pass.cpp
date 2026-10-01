// SPDX-License-Identifier: GPL-2.0-only
/* Generate an IRQ registration route from native BTF field offsets. */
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
  std::string callback, lock;
  unsigned owner, array, deviceSize, mmio, status;
  unsigned counter, waitqueue, async, flags, sharedMask, modeMask, modeValue;
};

struct Route : PassInfoMixin<Route> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_RESTRICTED_IRQ_ROUTE_CONFIG");
    if (!path) return PreservedAnalyses::all();
    std::ifstream input(path);
    Rule rule;
    if (!(input >> rule.callback >> rule.lock >> rule.owner >> rule.array >>
          rule.deviceSize >> rule.mmio >> rule.status >> rule.counter >> rule.waitqueue >>
          rule.async >> rule.flags >> rule.sharedMask >> rule.modeMask >>
          rule.modeValue))
      report_fatal_error("invalid IRQ route config");
    Function *native = module.getFunction(rule.callback);
    if (!native || native->isDeclaration()) return PreservedAnalyses::all();
    GlobalVariable *lock = module.getGlobalVariable(rule.lock, true);
    if (!lock) report_fatal_error("selected IRQ lock missing");
    SmallVector<CallBase *> registrations;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallBase>(&instruction);
        if (call && call->getCalledFunction() &&
            call->getCalledFunction()->getName() == "request_threaded_irq" &&
            call->arg_size() == 6 && call->getArgOperand(1) == native)
          registrations.push_back(call);
      }
    if (registrations.empty())
      report_fatal_error("selected IRQ callback has no request_threaded_irq registration");

    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    Type *i8 = Type::getInt8Ty(context);
    Type *i32 = Type::getInt32Ty(context);
    Type *i64 = Type::getInt64Ty(context);
    Function *trampoline = Function::Create(native->getFunctionType(),
        GlobalValue::InternalLinkage, "ebpfos_generated_irq_route", module);
    trampoline->setAttributes(native->getAttributes());
    trampoline->setCallingConv(native->getCallingConv());
    BasicBlock *entry = BasicBlock::Create(context, "entry", trampoline);
    IRBuilder<> builder(entry);
    Value *irq = trampoline->getArg(0);
    Value *data = trampoline->getArg(1);
    auto address = [&](unsigned offset) -> Value * {
      return builder.CreateConstGEP1_64(i8, data, offset);
    };
    Value *flags = builder.CreateLoad(i32, address(rule.flags));
    Value *owner = builder.CreateLoad(pointer, address(rule.owner));
    Value *first = builder.CreateConstGEP1_64(i8, owner, rule.array);
    Value *index = builder.CreateUDiv(
        builder.CreateSub(builder.CreatePtrToInt(data, i64),
                          builder.CreatePtrToInt(first, i64)),
        ConstantInt::get(i64, rule.deviceSize));
    Value *mask = builder.CreateShl(ConstantInt::get(i32, 1),
                                    builder.CreateTrunc(index, i32));
    Value *mmio = builder.CreateLoad(pointer, address(rule.mmio));
    Value *status = builder.CreateConstGEP1_64(i8, mmio, rule.status);
    FunctionCallee dispatch = module.getOrInsertFunction(
        "ebpfos_restricted_irq_event", FunctionType::get(i32,
            {i32, pointer, pointer, pointer, pointer, pointer, pointer,
             pointer, pointer, i32, i32, i32, i32, i32}, false));
    cast<Function>(dispatch.getCallee())->setDSOLocal(true);
    Value *result = builder.CreateCall(dispatch,
        {irq, data, data, native, lock, address(rule.counter), address(rule.waitqueue),
         address(rule.async), status, mask, flags,
         ConstantInt::get(i32, rule.sharedMask),
         ConstantInt::get(i32, rule.modeMask),
         ConstantInt::get(i32, rule.modeValue)});
    builder.CreateRet(result);
    for (CallBase *call : registrations)
      call->setArgOperand(1, trampoline);
    errs() << "ebpfos restricted IRQ route: " << rule.callback << " registrations="
           << registrations.size() << "\n";
    return PreservedAnalyses::none();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-restricted-irq-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
