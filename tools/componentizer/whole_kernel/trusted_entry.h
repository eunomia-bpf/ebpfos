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
  ebpfos::declareDebugTags(source,"btf_decl_tag",{"component.entry/"+source.getName().str()});
  if (!module.getNamedGlobal("__wk_license")) {
    auto *value = ConstantDataArray::getString(context, "GPL");
    auto *license = new GlobalVariable(module, value->getType(), true,
        GlobalValue::ExternalLinkage, value, "__wk_license");
    license->setSection("license");
  }
  return &source;
}
}
