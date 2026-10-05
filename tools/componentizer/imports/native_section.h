// SPDX-License-Identifier: GPL-2.0-only
// Native storage convention survives rebinding an LLVM global to .ksyms.
#pragma once
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Metadata.h"

namespace ebpfos {
inline llvm::StringRef nativeSection(const llvm::GlobalVariable &global) {
  if (auto *source = global.getMetadata("ebpfos.native.section"))
    if (source->getNumOperands() == 1)
      if (auto *name = llvm::dyn_cast_or_null<llvm::MDString>(source->getOperand(0)))
        return name->getString();
  return global.getSection();
}
}
