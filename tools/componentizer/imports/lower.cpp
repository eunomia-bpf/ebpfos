// SPDX-License-Identifier: GPL-2.0
/* Bind imports selected by the BTF/AST generator to registered kfuncs. */
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

#include <cstdlib>
#include <fstream>
#include <string>

using namespace llvm;

namespace {
class BindImports : public PassInfoMixin<BindImports> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("U_BOUND_PAIRS");
    if (!path) return PreservedAnalyses::all();
    std::ifstream input(path);
    if (!input) report_fatal_error("cannot read generated import bindings");
    std::string row;
    std::getline(input, row);
    bool changed = false;
    // On 64-bit Linux, get_jiffies_64() reads the same `jiffies` word.
    // Helper 118 retains each source load as a fresh clock read without a
    // native global address or an untyped ksym relocation.
    if (GlobalVariable *jiffies = module.getGlobalVariable("jiffies")) {
      if (jiffies->isDeclaration() && jiffies->getValueType()->isIntegerTy(64)) {
        SmallVector<LoadInst *, 8> loads;
        for (User *user : jiffies->users()) {
          auto *load = dyn_cast<LoadInst>(user);
          if (!load || load->getPointerOperand() != jiffies ||
              !load->getType()->isIntegerTy(64)) {
            loads.clear();
            break;
          }
          loads.push_back(load);
        }
        for (LoadInst *load : loads) {
          IRBuilder<> builder(load);
          builder.SetCurrentDebugLocation(load->getDebugLoc());
          FunctionType *type = FunctionType::get(builder.getInt64Ty(), false);
          Value *helper = ConstantExpr::getIntToPtr(
              ConstantInt::get(builder.getInt64Ty(), 118), builder.getPtrTy());
          Value *value = builder.CreateCall(type, helper);
          load->replaceAllUsesWith(value);
          load->eraseFromParent();
          changed = true;
        }
        if (!loads.empty() && jiffies->use_empty()) jiffies->eraseFromParent();
      }
    }
    while (std::getline(input, row)) {
      size_t first = row.find('\t');
      size_t second = row.find('\t', first + 1);
      if (first == std::string::npos || second == std::string::npos ||
          row.substr(second + 1) != "bound")
        continue;
      for (const std::string &name : {row.substr(0, first),
                                      row.substr(first + 1, second - first - 1)}) {
        Function *function = module.getFunction(name);
        if (!function || !function->isDeclaration()) continue;
        function->setName("bpf_ebpfos_import_" + name);
        if (DISubprogram *old = function->getSubprogram())
          function->setSubprogram(DISubprogram::get(
              module.getContext(), old->getScope(), function->getName(),
              function->getName(), old->getFile(), old->getLine(),
              old->getType(), old->getScopeLine(), nullptr, 0, 0,
              old->getFlags(), old->getSPFlags(), old->getUnit()));
        function->setSection(".ksyms");
        changed = true;
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-bound-imports", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineStartEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  if (std::getenv("U_BOUND_PAIRS")) passes.addPass(BindImports());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "u-bound-imports") return false;
                  passes.addPass(BindImports());
                  return true;
                });
          }};
}
