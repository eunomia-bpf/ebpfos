// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Function.h"
#include "llvm/ADT/SmallVector.h"

namespace ebpfos::native_set {
// An existing ksym declaration is already a typed external boundary. Cutting
// an eBPF body must retain its section, debug prototype and contract metadata.
// Definitions cut from the closure remain ordinary unresolved eBPF callees.
inline bool preserveExtractedDeclaration(const llvm::Function &source,
                                         llvm::Function &target) {
  if (!source.isDeclaration() || source.getSection() != ".ksyms")
    return false;
  target.setSection(source.getSection());
  llvm::SmallVector<std::pair<unsigned, llvm::MDNode *>, 8> metadata;
  source.getAllMetadata(metadata);
  for (auto &item : metadata)
    target.setMetadata(item.first, item.second);
  return true;
}
} // namespace ebpfos::native_set
