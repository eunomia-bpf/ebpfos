// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "numeric_address_uses.h"

namespace ebpfos {
// Reading an address representation does not acquire a reference or a pointer
// capability. Accept only NULL equality and explicit conversions whose complete
// use graphs stay numeric; no dereference, pointer return, store or escape.
inline bool numericPointerRead(llvm::Value &root) {
  using namespace llvm;
  if (!root.getType()->isPointerTy() || root.getType()->getPointerAddressSpace()) return false;
  SmallVector<Value *, 8> pending{&root};
  SmallPtrSet<Value *, 16> seen;
  while (!pending.empty()) {
    auto *value = pending.pop_back_val();
    if (!seen.insert(value).second) continue;
    for (User *user : value->users()) {
      if (isa<DbgVariableIntrinsic>(user)) continue;
      if (auto *integer = dyn_cast<PtrToIntInst>(user)) {
        if (integer->getPointerOperand() != value || !numericAddressUses(*integer)) return false;
        continue;
      }
      if (auto *compare = dyn_cast<ICmpInst>(user)) {
        if (!compare->isEquality() || !isa<ConstantPointerNull>(
            compare->getOperand(compare->getOperand(0) == value ? 1 : 0))) return false;
        continue;
      }
      if (auto *cast = dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace()) return false;
        pending.push_back(cast);
        continue;
      }
      return false;
    }
  }
  return true;
}
} // namespace ebpfos
