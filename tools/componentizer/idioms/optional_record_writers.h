// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_source_record_arguments.h"
#include "llvm/IR/GlobalVariable.h"

namespace ebpfos {
inline bool optionalRecordDefaultObject(llvm::Value *value, llvm::DICompositeType &record) {
  using namespace llvm;
  auto *global = dyn_cast<GlobalVariable>(value);
  if (!global || global->isDeclaration() || global->isConstant() ||
      global->isThreadLocal() || global->isInterposable() || global->getAddressSpace()) return false;
  // Both arms describe the same complete source object. The shared field
  // proof checks every access; a scalar field cannot authorize other fields
  // or confer a pointee/reference capability through this choice.
  auto size = global->getParent()->getDataLayout().getTypeAllocSize(global->getValueType());
  if (size.isScalable() || size.getFixedValue() != record.getSizeInBits() / 8) return false;
  SmallVector<DIGlobalVariableExpression *, 2> descriptions;
  global->getDebugInfo(descriptions);
  if (descriptions.empty()) return false;
  for (auto *description : descriptions) {
    auto *variable = description->getVariable();
    if (!variable || !variable->getAnnotations().empty()) return false;
    std::set<std::pair<DIType *, DIType *>> seen;
    if (!component_link::sameSourceType(&record, mutableStorageType(variable->getType()), seen)) return false;
  }
  return true;
}
// A nullable source writer keeps the stock optional-memory ABI. An explicit
// source NULL observation distinguishes it from a required writer whose graph
// failed for some other reason. No caller promise or optimizer fact is added.
inline bool optionalRecordWriter(llvm::Argument &argument, llvm::DIType *source) {
  using namespace llvm;
  auto *record = writableSourceRecordType(argument, source);
  if (!record || argument.hasNonNullAttr() || argument.getDereferenceableBytes()) return false;
  bool observesNull = false;
  for (User *user : argument.users()) {
    auto *compare = dyn_cast<ICmpInst>(user);
    observesNull |= compare && compare->isEquality() &&
        (isa<ConstantPointerNull>(compare->getOperand(0)) ||
         isa<ConstantPointerNull>(compare->getOperand(1)));
  }
  if (!observesNull) return false;
  return writableSourceRecordArgument(argument, source, true, [&](Value *value) {
    return optionalRecordDefaultObject(value, *record);
  });
}
} // namespace ebpfos
