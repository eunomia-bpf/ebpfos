// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_effects.h"

namespace x86_effects {
inline void analyzeCpuStorage(llvm::Module &) {
  // Per-unit matching-image bindings select original BTF symbols. Remote
  // indices/dynamic allocations retain their original expressions until their
  // source bounds and lifetimes can be carried by a typed producer.
}
}
