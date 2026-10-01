// SPDX-License-Identifier: GPL-2.0-only
/* Bind a virtqueue's foreign owner path to the component's private image. */
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <fstream>
#include <string>

using namespace llvm;

namespace {
struct Rule {
  std::string callback;
  std::string queueDevice;
  uint64_t devicePrivate;
};

static Rule readRule() {
  const char *path = std::getenv("EBPFOS_VQ_OWNER_BIND_CONFIG");
  if (!path) report_fatal_error("missing virtqueue owner binding config");
  std::ifstream input(path);
  Rule rule;
    if (!(input >> rule.callback >> rule.queueDevice >> rule.devicePrivate))
    report_fatal_error("invalid virtqueue owner binding config");
  return rule;
}

static bool offsetIs(const DataLayout &layout, const GEPOperator *gep,
                     uint64_t expected) {
  APInt offset(layout.getIndexSizeInBits(gep->getPointerAddressSpace()), 0);
  return gep->accumulateConstantOffset(layout, offset) &&
         offset.getZExtValue() == expected;
}

struct BindOwner : PassInfoMixin<BindOwner> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Rule rule = readRule();
    Function *callback = module.getFunction(rule.callback);
    if (!callback || callback->isDeclaration())
      report_fatal_error("selected callback definition missing");
    const DataLayout &layout = module.getDataLayout();
    SmallVector<LoadInst *> uses;
    for (Instruction &instruction : instructions(callback)) {
      auto *owner = dyn_cast<LoadInst>(&instruction);
      if (!owner || !owner->getType()->isPointerTy()) continue;
      auto *privateField = dyn_cast<GEPOperator>(
          owner->getPointerOperand()->stripPointerCasts());
      if (!privateField ||
          !offsetIs(layout, privateField, rule.devicePrivate)) continue;
      Value *device = privateField->getPointerOperand()->stripPointerCasts();
      if (rule.queueDevice == "direct") {
        if (device != callback->getArg(0)) continue;
      } else {
        auto *deviceLoad = dyn_cast<LoadInst>(device);
        if (!deviceLoad) continue;
        auto *deviceField = dyn_cast<GEPOperator>(
            deviceLoad->getPointerOperand()->stripPointerCasts());
        if (!deviceField ||
            !offsetIs(layout, deviceField, std::stoull(rule.queueDevice)) ||
            deviceField->getPointerOperand()->stripPointerCasts() !=
                callback->getArg(0)) continue;
      }
      uses.push_back(owner);
    }
    if (uses.size() != 1)
      report_fatal_error("expected one native virtqueue owner path");
    LLVMContext &context = module.getContext();
    Type *pointer = PointerType::getUnqual(context);
    FunctionCallee binding = module.getOrInsertFunction(
        "ebpfos_private_owner", FunctionType::get(pointer, {pointer}, false));
    IRBuilder<> builder(uses[0]);
    Value *privateOwner = builder.CreateCall(binding, {callback->getArg(0)});
    uses[0]->replaceAllUsesWith(privateOwner);
    uses[0]->eraseFromParent();
    errs() << "ebpfos virtqueue owner binding: " << rule.callback << " paths=1\n";
    return PreservedAnalyses::none();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-vq-owner-bind", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback(
            [](StringRef name, ModulePassManager &manager,
               ArrayRef<PassBuilder::PipelineElement>) {
              if (name != "m3-vq-owner-bind") return false;
              manager.addPass(BindOwner());
              return true;
            });
      }};
}
