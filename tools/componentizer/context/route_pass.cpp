// SPDX-License-Identifier: GPL-2.0-only
/* Route a callback registration selected by generated native BTF offsets. */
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
  std::string callback;
  unsigned requestSize;
  unsigned timerOffset;
  unsigned statusOffset;
};

struct QueueRule {
  bool enabled = false;
  std::string callback;
  unsigned timerOffset;
  unsigned queueOffset;
  unsigned counterOffset;
  unsigned deviceOffset;
  unsigned rateOffset;
  uint64_t interval;
};

static QueueRule readQueueRule() {
  QueueRule rule;
  const char *path = std::getenv("EBPFOS_RESTRICTED_QUEUE_TIMER_CONFIG");
  if (!path) return rule;
  std::ifstream input(path);
  if (!(input >> rule.callback >> rule.timerOffset >> rule.queueOffset >>
        rule.counterOffset >> rule.deviceOffset >> rule.rateOffset >>
        rule.interval))
    report_fatal_error("invalid queue timer route config");
  rule.enabled = true;
  return rule;
}

static Rule readRule() {
  const char *path = std::getenv("EBPFOS_RESTRICTED_ROUTE_CONFIG");
  if (!path) report_fatal_error("EBPFOS_RESTRICTED_ROUTE_CONFIG is required");
  std::ifstream input(path);
  Rule rule;
  if (!(input >> rule.callback >> rule.requestSize >> rule.timerOffset >>
        rule.statusOffset))
    report_fatal_error("invalid restricted route config");
  return rule;
}

struct Route : PassInfoMixin<Route> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Rule rule = readRule();
    Function *native = module.getFunction(rule.callback);
    if (!native || native->isDeclaration()) return PreservedAnalyses::all();
    SmallVector<CallBase *> registrations;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallBase>(&instruction);
        if (call && call->getCalledFunction() &&
            call->getCalledFunction()->getName() == "hrtimer_setup" &&
            call->arg_size() == 4 && call->getArgOperand(1) == native)
          registrations.push_back(call);
      }
    if (registrations.empty())
      report_fatal_error("selected timer callback has no hrtimer_setup registration");

    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    Type *u8 = Type::getInt8Ty(context);
    Type *i32 = Type::getInt32Ty(context);
    Function *trampoline = Function::Create(native->getFunctionType(),
        GlobalValue::ExternalLinkage, "ebpfos_generated_timer_route", module);
    trampoline->setDSOLocal(true);
    BasicBlock *entry = BasicBlock::Create(context, "entry", trampoline);
    IRBuilder<> builder(entry);
    Value *timer = trampoline->getArg(0);
    Value *command = builder.CreateConstGEP1_64(u8, timer, -(int64_t)rule.timerOffset);
    Value *request = builder.CreateConstGEP1_64(u8, command, -(int64_t)rule.requestSize);
    Value *statusPointer = builder.CreateConstGEP1_64(u8, command, rule.statusOffset);
    Value *status = builder.CreateLoad(u8, statusPointer);
    FunctionCallee dispatch = module.getOrInsertFunction(
        "ebpfos_restricted_block_timer", FunctionType::get(i32,
            {pointer, pointer, pointer, u8}, false));
    cast<Function>(dispatch.getCallee())->setDSOLocal(true);
    Value *result = builder.CreateCall(dispatch, {request, timer, native, status});
    builder.CreateRet(result);
    for (CallBase *call : registrations)
      call->setArgOperand(1, trampoline);
    errs() << "ebpfos restricted timer route: " << rule.callback << " registrations="
           << registrations.size() << "\n";

    QueueRule queueRule = readQueueRule();
    if (queueRule.enabled) {
      Function *queueNative = module.getFunction(queueRule.callback);
      if (queueNative && !queueNative->isDeclaration()) {
        SmallVector<CallBase *> queueRegistrations;
        for (Function &function : module)
          for (Instruction &instruction : instructions(function)) {
            auto *call = dyn_cast<CallBase>(&instruction);
            if (call && call->getCalledFunction() &&
                call->getCalledFunction()->getName() == "hrtimer_setup" &&
                call->arg_size() == 4 && call->getArgOperand(1) == queueNative)
              queueRegistrations.push_back(call);
          }
        if (queueRegistrations.empty())
          report_fatal_error("selected queue timer has no hrtimer_setup registration");
        Function *queueTrampoline = Function::Create(queueNative->getFunctionType(),
            GlobalValue::ExternalLinkage, "ebpfos_generated_queue_timer_route", module);
        queueTrampoline->setDSOLocal(true);
        BasicBlock *queueEntry = BasicBlock::Create(context, "entry", queueTrampoline);
        IRBuilder<> queueBuilder(queueEntry);
        Value *queueTimer = queueTrampoline->getArg(0);
        Value *owner = queueBuilder.CreateConstGEP1_64(
            u8, queueTimer, -(int64_t)queueRule.timerOffset);
        Value *q = queueBuilder.CreateLoad(pointer, queueBuilder.CreateConstGEP1_64(
            u8, owner, queueRule.queueOffset));
        Value *counter = queueBuilder.CreateConstGEP1_64(
            u8, owner, queueRule.counterOffset);
        Value *device = queueBuilder.CreateLoad(pointer,
            queueBuilder.CreateConstGEP1_64(u8, owner, queueRule.deviceOffset));
        Value *rate = queueBuilder.CreateLoad(i32,
            queueBuilder.CreateConstGEP1_64(u8, device, queueRule.rateOffset));
        FunctionCallee queueDispatch = module.getOrInsertFunction(
            "ebpfos_restricted_block_queue_timer", FunctionType::get(i32,
                {pointer, pointer, pointer, pointer, i32, Type::getInt64Ty(context)},
                false));
        cast<Function>(queueDispatch.getCallee())->setDSOLocal(true);
        Value *queueResult = queueBuilder.CreateCall(queueDispatch,
            {q, queueTimer, queueNative, counter, rate,
             ConstantInt::get(Type::getInt64Ty(context), queueRule.interval)});
        queueBuilder.CreateRet(queueResult);
        for (CallBase *call : queueRegistrations)
          call->setArgOperand(1, queueTrampoline);
        errs() << "ebpfos restricted queue timer route: " << queueRule.callback
               << " registrations=" << queueRegistrations.size() << "\n";
      }
    }
    return PreservedAnalyses::none();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-restricted-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineStartEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
