// SPDX-License-Identifier: GPL-2.0-only
// Preserve each surviving C definition as a callable BPF global subprogram.
#include "llvm/IR/Module.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <set>
#include <string>

using namespace llvm;

namespace {
struct ProviderClosure : PassInfoMixin<ProviderClosure> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *text = std::getenv("U_PROVIDER_ROOTS");
    if (!text) report_fatal_error("U_PROVIDER_ROOTS is required");
    SmallVector<StringRef> names;
    StringRef(text).split(names, ',', -1, false);
    std::set<std::string> roots;
    for (StringRef name : names) roots.insert(name.str());
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      if (roots.count(function.getName().str()))
        function.setLinkage(GlobalValue::ExternalLinkage);
      else if (!function.hasLocalLinkage())
        function.setLinkage(GlobalValue::InternalLinkage);
    }
    for (GlobalVariable &global : module.globals())
      if (!global.isDeclaration() && !global.hasLocalLinkage() &&
          !global.getName().starts_with("llvm."))
        global.setLinkage(GlobalValue::InternalLinkage);
    for (StringRef name : {"llvm.used", "llvm.compiler.used"})
      if (GlobalVariable *global = module.getGlobalVariable(name, true))
        global->eraseFromParent();
    return PreservedAnalyses::none();
  }
};

struct GlobalSubprograms : PassInfoMixin<GlobalSubprograms> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    // Native registration sections publish symbols to the Linux image. They
    // are not component calls; their relocations otherwise appear to libbpf
    // as unresolved imports. Keep executable and unknown assembly intact.
    SmallVector<StringRef> asmLines;
    StringRef(module.getModuleInlineAsm()).split(asmLines, '\n', -1, false);
    std::string keptAsm;
    StringRef closing;
    for (StringRef line : asmLines) {
      StringRef trimmed = line.trim();
      if (!closing.empty()) {
        if (trimmed.starts_with(".section") ||
            trimmed.starts_with(".pushsection"))
          report_fatal_error("nested native registration assembly");
        if (trimmed.starts_with(closing)) closing = "";
        continue;
      }
      bool registration = trimmed.starts_with(".section") &&
                          trimmed.contains("\"a\"") &&
                          (trimmed.contains(".export_symbol") ||
                           trimmed.contains(".initcall") ||
                           trimmed.contains("__tracepoints_ptrs"));
      bool annotation = trimmed.starts_with(".pushsection .discard.");
      if (registration || annotation) {
        StringRef end = annotation ? ".popsection" : ".previous";
        if (!trimmed.contains(end)) closing = end;
        changed = true;
        continue;
      }
      keptAsm.append(line.str()).append("\n");
    }
    if (!closing.empty()) report_fatal_error("unterminated native registration section");
    if (changed) module.setModuleInlineAsm(keptAsm);
    for (Function &function : module) {
      if (function.isDeclaration() || function.getName().starts_with("llvm."))
        continue;
      if (function.hasLocalLinkage()) {
        function.setLinkage(GlobalValue::ExternalLinkage);
        function.setDSOLocal(true);
        // Kernel text sections are not BPF entry sections. These definitions
        // are called as subprograms from the component's selected entry.
        function.setSection("");
        changed = true;
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-global-subprograms", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name == "u-provider-closure")
                    manager.addPass(ProviderClosure());
                  else if (name == "u-global-subprograms")
                    manager.addPass(GlobalSubprograms());
                  else return false;
                  return true;
                });
          }};
}
