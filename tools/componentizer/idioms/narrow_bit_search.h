// SPDX-License-Identifier: GPL-2.0-only
// Recover a low-byte binary search without guessing from a function name.
#pragma once
#include "shared_scalar_calls.h"
namespace ebpfos {
struct SharedScalarCalls : llvm::PassInfoMixin<SharedScalarCalls> {
 llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &) {
  unsigned changed=shareScalarCalls(module);
  return changed?llvm::PreservedAnalyses::none():llvm::PreservedAnalyses::all();
 }
};
}
