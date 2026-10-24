// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalVariable.h"

namespace ebpfos {
// Bound compiler enumeration and generated decoder size, never source execution
// or verifier work budgets. Every generated body still undergoes admission.
inline constexpr unsigned MaxFiniteSymbolChoices=256;
// Existing external data symbols retain their ordinary linker identity. A
// private, address-insignificant constant sequence can instead be copied into
// the decoder's unit. Never duplicate private state or observable addresses.
inline bool compiledFiniteResultGlobal(const llvm::GlobalVariable &global) {
  if (!global.hasInitializer() || global.isInterposable() || global.isThreadLocal() ||
      global.getAddressSpace() || global.getMetadata("ebpfos.percpu.symbol") ||
      global.getSection().contains(".data..percpu")) return false;
  return !global.hasLocalLinkage() ||
      (global.isConstant() && global.hasGlobalUnnamedAddr() &&
       llvm::isa<llvm::ConstantDataSequential>(global.getInitializer()));
}
} // namespace ebpfos
