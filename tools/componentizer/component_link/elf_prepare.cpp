// SPDX-License-Identifier: GPL-2.0-only
// Prepare BPF objects for libbpf's ordinary ELF linker.
#include "../debug_linkage.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
namespace {
struct ElfPrepare : llvm::PassInfoMixin<ElfPrepare> {
 llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
  bool changed = false;
  for (auto &function : module) {
   // Native unwind records describe neither BPF instructions nor JIT frames.
   // libbpf ignores them on load and cannot relocate them during static link.
   if (module.getTargetTriple().rfind("bpf", 0) == 0 && function.hasFnAttribute(llvm::Attribute::UWTable)) {
    function.removeFnAttr(llvm::Attribute::UWTable); changed = true;
   }
   auto *scope = function.getSubprogram();
   if (function.isDeclaration() || !scope) continue;
   if (scope->getName() == function.getName() && scope->getLinkageName() == function.getName()) continue;
   auto *revised = llvm::DISubprogram::getDistinct(module.getContext(),
    scope->getScope(), function.getName(), function.getName(), scope->getFile(), scope->getLine(),
    scope->getType(), scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
    scope->getThisAdjustment(), scope->getFlags(), scope->getSPFlags(), scope->getUnit(),
    scope->getTemplateParams(), scope->getDeclaration(), nullptr, scope->getThrownTypes(),
    scope->getAnnotations(), scope->getTargetFuncName());
   ebpfos::rebaseDebugSubprogram(function, revised); changed = true;
  }
  return changed ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo() {
 return {LLVM_PLUGIN_API_VERSION, "component-elf-preparation", LLVM_VERSION_STRING,
  [](llvm::PassBuilder &builder) {
   builder.registerPipelineParsingCallback([](llvm::StringRef name, llvm::ModulePassManager &passes,
    llvm::ArrayRef<llvm::PassBuilder::PipelineElement>) {
     if (name != "ebpfos-component-elf") return false;
     passes.addPass(ElfPrepare()); return true;
   });
  }};
}
