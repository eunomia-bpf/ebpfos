// SPDX-License-Identifier: GPL-2.0-only
/* Generate a virtqueue callback route for the generic NAPI effect. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <vector>

using namespace llvm;

namespace {
struct Rule {
  std::string callback, registration, removals, elementType;
  unsigned queueDevice, devicePrivate, queueIndex, ownerArray;
  unsigned elementSize, elementQueue, elementNapi, elementCalls, divisor;
  unsigned indexBias, flags;
};

static std::vector<Rule> readRules() {
  const char *path = std::getenv("EBPFOS_VQ_NAPI_ROUTE_CONFIG");
  if (!path) report_fatal_error("missing virtqueue NAPI route config");
  std::ifstream input(path);
  std::vector<Rule> rules;
  std::string line;
  while (std::getline(input, line)) {
    if (line.empty()) continue;
    std::istringstream fields(line);
    Rule rule;
    if (!(fields >> rule.callback >> rule.registration >> rule.removals >>
          rule.elementType >> rule.queueDevice >> rule.devicePrivate >>
          rule.queueIndex >> rule.ownerArray >> rule.elementSize >>
          rule.elementQueue >> rule.elementNapi >> rule.elementCalls >>
          rule.divisor >> rule.indexBias >> rule.flags) || !rule.divisor)
      report_fatal_error("invalid virtqueue NAPI route config");
    rules.push_back(rule);
  }
  if (rules.empty()) report_fatal_error("empty virtqueue NAPI route config");
  return rules;
}

static bool queueStore(StoreInst *store, const Rule &rule) {
  if (!store || !store->getValueOperand()->getType()->isPointerTy())
    return false;
  auto *gep = dyn_cast<GEPOperator>(
      store->getPointerOperand()->stripPointerCasts());
  if (!gep || !gep->getSourceElementType()->isStructTy()) return false;
  auto *type = cast<StructType>(gep->getSourceElementType());
  if (!type->hasName() || type->getName() != "struct." + rule.elementType)
    return false;
  // The one-index GEP denotes the first field of a dynamically indexed
  // element. Other fields need an explicit field GEP and are not matched.
  return rule.elementQueue == 0 && gep->getNumIndices() == 1;
}

struct Route : PassInfoMixin<Route> {
  bool routeOne(Module &module, const Rule &rule) {
    Function *native = module.getFunction(rule.callback);
    if (!native || native->isDeclaration())
      return false;
    Function *registration = module.getFunction(rule.registration);
    if (!registration || registration->isDeclaration() ||
        registration->arg_empty())
      report_fatal_error("NAPI registration function missing");
    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    Type *i8 = Type::getInt8Ty(context);
    Type *i32 = Type::getInt32Ty(context);
    Type *i64 = Type::getInt64Ty(context);
    Type *voidType = Type::getVoidTy(context);
    IRBuilder<> builder(context);
    Function *trampoline = Function::Create(native->getFunctionType(),
        GlobalValue::InternalLinkage,
        "ebpfos_generated_vq_napi_route_" + rule.callback, module);
    trampoline->setAttributes(native->getAttributes());
    trampoline->setCallingConv(native->getCallingConv());
    builder.SetInsertPoint(BasicBlock::Create(context, "entry", trampoline));
    Value *vq = trampoline->getArg(0);
    Value *device = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, vq, rule.queueDevice));
    Value *owner = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, device, rule.devicePrivate));
    Value *array = builder.CreateLoad(pointer,
        builder.CreateConstGEP1_64(i8, owner, rule.ownerArray));
    Value *index = builder.CreateZExt(builder.CreateLoad(i32,
        builder.CreateConstGEP1_64(i8, vq, rule.queueIndex)), i64);
    Value *offset = builder.CreateMul(
        builder.CreateUDiv(
            builder.CreateSub(index, ConstantInt::get(i64, rule.indexBias)),
            ConstantInt::get(i64, rule.divisor)),
        ConstantInt::get(i64, rule.elementSize));
    Value *element = builder.CreateGEP(i8, array, offset);
    Value *napi = builder.CreateConstGEP1_64(i8, element, rule.elementNapi);
    Value *calls = rule.elementCalls == UINT32_MAX ?
        ConstantPointerNull::get(cast<PointerType>(pointer)) :
        builder.CreateConstGEP1_64(i8, element, rule.elementCalls);
    FunctionCallee dispatch = module.getOrInsertFunction(
        "ebpfos_restricted_napi", FunctionType::get(voidType,
            {pointer, pointer, pointer, pointer, i32}, false));
    cast<Function>(dispatch.getCallee())->setDSOLocal(true);
    builder.CreateCall(dispatch, {vq, native, napi, calls,
                                  ConstantInt::get(i32, rule.flags)});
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
    if (!callbackStores)
      report_fatal_error("NAPI callback has no registration store");

    FunctionCallee add = module.getOrInsertFunction(
        "ebpfos_restricted_napi_register",
        FunctionType::get(voidType, {pointer, pointer}, false));
    cast<Function>(add.getCallee())->setDSOLocal(true);
    SmallVector<StoreInst *> stores;
    for (Instruction &instruction : instructions(registration))
      if (auto *store = dyn_cast<StoreInst>(&instruction);
          queueStore(store, rule))
        stores.push_back(store);
    if (stores.size() != 1)
      report_fatal_error("expected one NAPI queue registration store");
    builder.SetInsertPoint(stores[0]->getNextNode());
    builder.CreateCall(add, {stores[0]->getValueOperand(),
                             registration->getArg(0)});

    FunctionCallee remove = module.getOrInsertFunction(
        "ebpfos_restricted_napi_unregister",
        FunctionType::get(voidType, {pointer}, false));
    cast<Function>(remove.getCallee())->setDSOLocal(true);
    std::stringstream names(rule.removals);
    std::string name;
    unsigned removalCount = 0;
    while (std::getline(names, name, ',')) {
      Function *function = module.getFunction(name);
      if (!function || function->isDeclaration() || function->arg_empty())
        report_fatal_error("NAPI teardown function missing");
      builder.SetInsertPoint(&*function->getEntryBlock().getFirstInsertionPt());
      Value *deviceOwner = builder.CreateLoad(pointer,
          builder.CreateConstGEP1_64(i8, function->getArg(0),
                                      rule.devicePrivate));
      builder.CreateCall(remove, {deviceOwner});
      ++removalCount;
    }
    // A failed init may have registered some queues before returning.
    SmallVector<ReturnInst *> returns;
    for (Instruction &instruction : instructions(registration))
      if (auto *ret = dyn_cast<ReturnInst>(&instruction))
        returns.push_back(ret);
    for (ReturnInst *ret : returns) {
      builder.SetInsertPoint(ret);
      Value *failed = builder.CreateICmpNE(ret->getReturnValue(),
          ConstantInt::get(ret->getReturnValue()->getType(), 0));
      Instruction *thenTerm = SplitBlockAndInsertIfThen(failed, ret, false);
      builder.SetInsertPoint(thenTerm);
      builder.CreateCall(remove, {registration->getArg(0)});
    }
    errs() << "ebpfos virtqueue NAPI route: " << rule.callback
           << " callback_stores=" << callbackStores
           << " queue_stores=1 teardown=" << removalCount << "\n";
    return true;
  }

  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    for (const Rule &rule : readRules())
      changed |= routeOne(module, rule);
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-vq-napi-route", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerOptimizerLastEPCallback(
            [](ModulePassManager &manager, OptimizationLevel) {
              manager.addPass(Route());
            });
      }};
}
