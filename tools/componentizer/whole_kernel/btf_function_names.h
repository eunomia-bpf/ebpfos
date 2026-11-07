// SPDX-License-Identifier: GPL-2.0-only
// Measurement names distinguish LTO functions whose source debug names collide.
#pragma once
#include "../debug_linkage.h"
#include "llvm/IR/Module.h"
namespace wk {
inline std::string btfFunctionName(llvm::StringRef symbol) {
  std::string name = "__wk_btf_";
  for (unsigned char byte : symbol) {
    name += "0123456789abcdef"[byte >> 4];
    name += "0123456789abcdef"[byte & 15];
  }
  return name;
}
inline bool nameBtfFunctions(llvm::Module &module, bool nativeExports = false) {
  bool changed = false;
  for (llvm::Function &function : module) {
    auto *scope = function.getSubprogram();
    if (function.isDeclaration() || !scope || (nativeExports && function.hasLocalLinkage())) continue;
    std::string name = nativeExports ? function.getName().str() : btfFunctionName(function.getName());
    if (scope->getName() == name && scope->getLinkageName() == name) continue;
    auto *revised = llvm::DISubprogram::getDistinct(module.getContext(),
        scope->getScope(), name, name, scope->getFile(), scope->getLine(),
        scope->getType(), scope->getScopeLine(), scope->getContainingType(),
        scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
        scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(),
        scope->getDeclaration(), nullptr, scope->getThrownTypes(),
        scope->getAnnotations(), scope->getTargetFuncName());
    ebpfos::rebaseDebugSubprogram(function, revised);
    changed = true;
  }
  return changed;
}
// Units linked into one package bring their own internal functions. The IR
// linker gives them distinct names, but the BTF names each unit gave them can
// collide, and the JIT names a call target by its BTF name (tree B run of
// 2026-11-07: one program held 25 different _printk.ebpfos.va.0). Colliding
// local functions take their distinct IR names. Appended here so the earlier
// definitions, and the tools that use only them, keep their bytes.
inline bool distinctBtfFunctions(llvm::Module &module) {
  llvm::StringMap<unsigned> uses;
  for (llvm::Function &function : module)
    if (auto *scope = function.getSubprogram(); scope && !function.isDeclaration())
      ++uses[scope->getName()];
  bool changed = false;
  for (llvm::Function &function : module) {
    auto *scope = function.getSubprogram();
    if (function.isDeclaration() || !scope || !function.hasLocalLinkage() ||
        uses.lookup(scope->getName()) < 2) continue;
    std::string name = btfFunctionName(function.getName());
    if (scope->getName() == name) continue;
    auto *revised = llvm::DISubprogram::getDistinct(module.getContext(),
        scope->getScope(), name, name, scope->getFile(), scope->getLine(),
        scope->getType(), scope->getScopeLine(), scope->getContainingType(),
        scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
        scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(),
        scope->getDeclaration(), nullptr, scope->getThrownTypes(),
        scope->getAnnotations(), scope->getTargetFuncName());
    ebpfos::rebaseDebugSubprogram(function, revised);
    changed = true;
  }
  return changed;
}
}
