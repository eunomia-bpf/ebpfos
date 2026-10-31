// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Function.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Transforms/Utils/ValueMapper.h"

namespace ebpfos::native_set {
// An existing ksym declaration is already a typed external boundary. Cutting
// an eBPF body must retain its section, debug prototype and contract metadata.
// Definitions cut from the closure remain ordinary unresolved eBPF callees.
inline bool isExtractedNativeDeclaration(const llvm::Function &source) {
  return source.isDeclaration() && source.getSection() == ".ksyms";
}
inline bool preserveExtractedDeclaration(const llvm::Function &source,
                                         llvm::Function &target,
                                         llvm::ValueToValueMapTy &mapping,
                                         llvm::ValueMaterializer *materializer = nullptr) {
  if (!isExtractedNativeDeclaration(source))
    return false;
  target.setSection(source.getSection());
  llvm::SmallVector<std::pair<unsigned, llvm::MDNode *>, 8> metadata;
  source.getAllMetadata(metadata);
  for (auto &item : metadata)
    target.setMetadata(item.first, llvm::MapMetadata(item.second, mapping,
        llvm::RF_None, nullptr, materializer));
  return true;
}
} // namespace ebpfos::native_set
