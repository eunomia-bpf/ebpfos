// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_context.h"
#include "../debug_linkage.h"
#include "llvm/IR/DIBuilder.h"

namespace wk {
// Expose the actual C function as the program entry. Its BTF prototype and
// native frame describe the arguments and results; there is no synthetic
// context reader or load-only caller between the entry and its body.
inline llvm::Function *appendTrustedEntry(llvm::Module &module,
                                         llvm::Function &source,
                                         llvm::StringRef section,
                                         llvm::StringRef suffix) {
  using namespace llvm;
  auto &context = module.getContext();
  source.setSection(section);
  source.setLinkage(GlobalValue::ExternalLinkage);
  ebpfos::normalizeDebugLinkage(source);
  if (auto *scope = source.getSubprogram()) {
    std::string tag = "component.entry/" + source.getName().str();
    SmallVector<Metadata *, 8> annotations;
    if (scope->getAnnotations())
      for (const MDOperand &annotation : scope->getAnnotations()->operands())
        annotations.push_back(annotation.get());
    bool present = false;
    for (Metadata *annotation : annotations) {
      auto *node = dyn_cast<MDTuple>(annotation);
      auto *kind = node && node->getNumOperands() == 2 ? dyn_cast<MDString>(node->getOperand(0)) : nullptr;
      auto *value = node && node->getNumOperands() == 2 ? dyn_cast<MDString>(node->getOperand(1)) : nullptr;
      present |= kind && value && kind->getString() == "btf_decl_tag" && value->getString() == tag;
    }
    if (!present) {
      annotations.push_back(MDTuple::get(context, {MDString::get(context, "btf_decl_tag"),
                                                 MDString::get(context, tag)}));
      auto *replacement = DISubprogram::getDistinct(context, scope->getScope(), scope->getName(),
          scope->getLinkageName(), scope->getFile(), scope->getLine(), scope->getType(),
          scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
          scope->getThisAdjustment(), scope->getFlags(), scope->getSPFlags(), scope->getUnit(),
          scope->getTemplateParams(), scope->getDeclaration(), scope->getRetainedNodes(),
          scope->getThrownTypes(), MDTuple::get(context, annotations), scope->getTargetFuncName());
      ebpfos::rebaseDebugSubprogram(source, replacement);
    }
  }
  if (!module.getNamedGlobal("__wk_license")) {
    auto *value = ConstantDataArray::getString(context, "GPL");
    auto *license = new GlobalVariable(module, value->getType(), true,
        GlobalValue::ExternalLinkage, value, "__wk_license");
    license->setSection("license");
  }
  return &source;
}
}
