// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_effects.h"

namespace x86_effects {
inline void analyzeCpuStorage(llvm::Module &) {
  // Retain source areas, template addresses, CPU arguments and offset reads.
  // Selection cannot be replaced until the stock typed-section producer is
  // admitted. In particular, do not rewrite CPU indices into array pointers.
}
}
