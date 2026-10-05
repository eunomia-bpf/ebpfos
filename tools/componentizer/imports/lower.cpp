// SPDX-License-Identifier: GPL-2.0
/* Bind native-only imports to registered kfuncs after component resolution. */
#include "llvm/IR/Module.h"
#include "llvm/IR/DIBuilder.h"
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
    // The x86 APIC static call is supplied by assembly, so it has no IR
    // definition or BTF prototype. Bind its native calling convention to
    // the non-sleeping IPI effect without changing either argument.
    if (Function *ipi = module.getFunction("__SCT__apic_call_send_IPI")) {
      FunctionType *type = ipi->getFunctionType();
      if (ipi->isDeclaration() && !ipi->getMetadata("ebpfos.component.import") &&
          type->getReturnType()->isVoidTy() &&
          type->getNumParams() == 2 && type->getParamType(0)->isIntegerTy(32) &&
          type->getParamType(1)->isIntegerTy(32)) {
        ipi->setName("bpf_ebpfos_effect_send_ipi");
        if (DISubprogram *old = ipi->getSubprogram())
          ipi->setSubprogram(DISubprogram::get(
              module.getContext(), old->getScope(), ipi->getName(),
              ipi->getName(), old->getFile(), old->getLine(),
              old->getType(), old->getScopeLine(), nullptr, 0, 0,
              old->getFlags(), old->getSPFlags(), old->getUnit()));
        else {
          NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
          auto *unit = units && units->getNumOperands() ?
              dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
          if (!unit) report_fatal_error("IPI effect requires BTF debug metadata");
          DIBuilder debug(module, true);
          DIFile *file = unit->getFile();
          DIType *cpu = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
          auto *prototype = debug.createSubroutineType(
              debug.getOrCreateTypeArray({nullptr, cpu, cpu}));
          ipi->setSubprogram(debug.createFunction(
              file, ipi->getName(), ipi->getName(), file, 0, prototype, 0,
              DINode::FlagPrototyped, DISubprogram::SPFlagOptimized));
          debug.finalize();
        }
        ipi->setSection(".ksyms");
        changed = true;
      }
    }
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
        // Component resolution owns this edge. A legacy native binding is
        // not its handle-bound L1 entry, even if the source names match.
        if (!function || !function->isDeclaration() ||
            function->getMetadata("ebpfos.component.import")) continue;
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
