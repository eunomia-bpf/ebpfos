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
}
