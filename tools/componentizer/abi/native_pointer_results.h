// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Module.h"

namespace ebpfos {
// AOT functions use the native call ABI from boot. Keep pointer results as
// pointers before optimization, so all uses retain their source meaning.
// The verifier still decides whether that ABI is verified or trusted.
inline bool nativePointerResults(const llvm::Module &module) {
  return module.getModuleFlag("ebpfos.native.pointer-results") != nullptr;
}
inline void useNativePointerResults(llvm::Module &module) {
  if (!nativePointerResults(module))
    module.addModuleFlag(llvm::Module::Error, "ebpfos.native.pointer-results", 1);
}
}
