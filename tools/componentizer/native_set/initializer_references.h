// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/GlobalVariable.h"

namespace ebpfos::native_set {
// A ksym declaration describes code references, not a materialized value in
// global data. LLVM can omit its FUNC BTF when only a data initializer uses it;
// libbpf also skips the resulting .rel.data. Preserve that initialization
// obligation instead of importing a symbol whose stored value becomes zero.
inline llvm::GlobalVariable *nativeDataInitializer(llvm::Function &source) {
  llvm::SmallVector<llvm::User *, 16> pending(source.users());
  llvm::SmallPtrSet<llvm::User *, 32> seen;
  while (!pending.empty()) {
    auto *user = pending.pop_back_val();
    if (!seen.insert(user).second)
      continue;
    if (auto *global = llvm::dyn_cast<llvm::GlobalVariable>(user)) {
      // Compiler retention has no runtime stored-value obligation.
      if (global->getName() == "llvm.used" ||
          global->getName() == "llvm.compiler.used")
        continue;
      return global;
    }
    // Follow nested aggregate/cast/alias constants. Instructions consume
    // values at runtime and are handled by the ordinary import/call checks.
    if (llvm::isa<llvm::Constant>(user))
      pending.append(user->user_begin(), user->user_end());
  }
  return nullptr;
}
} // namespace ebpfos::native_set
