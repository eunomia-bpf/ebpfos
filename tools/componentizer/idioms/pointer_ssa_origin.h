// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Instructions.h"
namespace ebpfos {
using namespace llvm;
inline bool sameOrigin(Value *value, Value *origin, SmallPtrSetImpl<Value *> &seen, bool &rooted) {
  if (value == origin) { rooted = true; return true; }
  if (!seen.insert(value).second) return true;
  if (auto *gep = dyn_cast<GetElementPtrInst>(value)) return sameOrigin(gep->getPointerOperand(), origin, seen, rooted);
  if (auto *phi = dyn_cast<PHINode>(value)) {
    for (Value *incoming : phi->incoming_values()) if (!sameOrigin(incoming, origin, seen, rooted)) return false;
    return true;
  }
  if (auto *select = dyn_cast<SelectInst>(value))
    return sameOrigin(select->getTrueValue(), origin, seen, rooted) && sameOrigin(select->getFalseValue(), origin, seen, rooted);
  return false;
}
}
