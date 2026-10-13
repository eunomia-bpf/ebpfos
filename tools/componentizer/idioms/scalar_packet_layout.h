// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/IR/Attributes.h"
#include "llvm/IR/DerivedTypes.h"
namespace ebpfos::scalar_packets {
using namespace llvm;
struct Shape {
  SmallVector<unsigned, 4> registers;
  SmallVector<unsigned, 8> tail;
};
inline Shape shape(FunctionType *type, AttributeList attributes = {}) {
  Shape result;
  // Keep the original register order when it already fits. Otherwise move
  // every memory pointer into a register. Converted address words always
  // occupy slots: ptrtoint cannot satisfy a stock scalar-register prototype.
  bool latePointer = false;
  for (unsigned i = 4; i < type->getNumParams(); ++i)
    latePointer |= type->getParamType(i)->isPointerTy();
  if (latePointer)
    for (unsigned i = 0; i < type->getNumParams(); ++i)
      if (type->getParamType(i)->isPointerTy()) result.registers.push_back(i);
  for (unsigned i = 0; i < type->getNumParams(); ++i)
    if (result.registers.size() < 4 && !is_contained(result.registers, i) &&
        !attributes.hasParamAttr(i, "ebpfos.address.word") &&
        !attributes.hasParamAttr(i, "ebpfos.scalar.index-tail"))
      result.registers.push_back(i);
  for (unsigned i = 0; i < type->getNumParams(); ++i)
    if (!is_contained(result.registers, i)) result.tail.push_back(i);
  return result;
}
inline bool eligible(FunctionType *type, AttributeList attributes = {}) {
  if (type->isVarArg()) return false;
  bool addressWord = false;
  for (unsigned i=0;i<type->getNumParams();++i)
    addressWord |= attributes.hasParamAttr(i,"ebpfos.address.word") ||
        attributes.hasParamAttr(i,"ebpfos.scalar.index-tail");
  if (type->getNumParams()<=5 && !addressWord) return false;
  auto word = [](Type *t) {
    return (t->isIntegerTy() && t->getIntegerBitWidth() <= 64) ||
           (t->isPointerTy() && t->getPointerAddressSpace() == 0);
  };
  auto *result = type->getReturnType();
  // Packing changes the inputs only. Keep a native pointer result and its
  // source description intact; stock verification still checks its value.
  if (!result->isVoidTy() && !word(result)) return false;
  for (unsigned i = 0; i < type->getNumParams(); ++i) {
    auto *t = type->getParamType(i);
    if (!word(t)) return false;
  }
  auto plan = shape(type, attributes);
  if (plan.registers.size() > 4) return false;
  for (unsigned index : plan.tail)
    if (!type->getParamType(index)->isIntegerTy()) return false;
  return true;
}
}
