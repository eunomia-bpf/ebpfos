// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Module.h"

namespace ebpfos {
// Extraction removes other functions' address users. Retain that source fact
// before choosing a private argument representation in an isolated unit. This
// is an ABI restriction, never a target set or a memory/entry permission.
inline bool fixedSourceCallable(const llvm::Function &function) {
  return function.hasFnAttribute("ebpfos.source.callable-registers");
}
inline unsigned retainSourceCallableRegisters(llvm::Module &module) {
  unsigned changed = 0;
  for (auto &function : module) {
    if (function.isDeclaration() || function.isIntrinsic() || function.isVarArg() ||
        function.arg_size() > 5 || fixedSourceCallable(function) ||
        !function.hasAddressTaken(nullptr, false, true, true, true, true)) continue;
    // Aggregate transports and wider source interfaces need their own ABI.
    bool registers = true;
    for (auto &argument : function.args()) {
      auto *type = argument.getType();
      registers &= type->isPointerTy() ||
          (type->isIntegerTy() && type->getIntegerBitWidth() <= 64);
    }
    if (!registers) continue;
    function.addFnAttr("ebpfos.source.callable-registers");
    ++changed;
  }
  return changed;
}
} // namespace ebpfos
