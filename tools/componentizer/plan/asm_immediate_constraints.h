// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/ADT/APInt.h"
#include "llvm/ADT/StringRef.h"

namespace asm_lifter {
// Select an immediate only when the source x86 constraint permits it.
// Otherwise an allowed register alternative retains the full input value.
inline bool acceptsImmediate(llvm::StringRef code,const llvm::APInt &value) {
  if (code=="i" || code=="n") return true;
  if (code=="e") return value.isSignedIntN(32);
  if (code=="I") return value.isIntN(5);
  if (code=="J") return value.isIntN(6);
  if (code=="K") return value.isSignedIntN(8);
  if (code=="N") return value.isIntN(8);
  return false;
}
} // namespace asm_lifter
