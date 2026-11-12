// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/IntrinsicInst.h"
#include <set>
namespace ebpfos::native_set {
using namespace llvm;
inline DIBasicType *scalarBasicType(DIType *type) {
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || (derived->getTag() != dwarf::DW_TAG_typedef &&
        derived->getTag() != dwarf::DW_TAG_const_type)) return nullptr;
    type = derived->getBaseType();
  }
  return dyn_cast_or_null<DIBasicType>(type);
}
inline bool booleanType(DIType *type) {
  auto *basic = scalarBasicType(type);
  return basic && basic->getEncoding() == dwarf::DW_ATE_boolean && basic->getSizeInBits() == 8;
}
// Clang describes a C _Bool register through an unsigned i1-to-byte debug
// conversion. It changes no executable bits: the native register is still i1.
inline bool booleanDescription(const DIExpression *expression, DIType *type) {
  auto operations = expression->getElements();
  if (operations.size() != 7 || operations[0] != dwarf::DW_OP_LLVM_convert ||
      operations[1] != 1 || operations[2] != dwarf::DW_ATE_unsigned ||
      operations[3] != dwarf::DW_OP_LLVM_convert || operations[4] != 8 ||
      operations[5] != dwarf::DW_ATE_unsigned || operations[6] != dwarf::DW_OP_stack_value) return false;
  return booleanType(type);
}
inline bool booleanDescription(DbgValueInst &value, Argument &argument) {
  return argument.getType()->isIntegerTy(1) &&
      booleanDescription(value.getExpression(), value.getVariable()->getType());
}
}
