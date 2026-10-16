// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/source_initializer_witnesses.h"
#include "../program_storage.h"
namespace ebpfos::native_set {
// Anonymous immutable byte strings have no C variable identity. LLVM's
// global unnamed-address promise permits their private constant storage.
// Named variables, mutable data and instruction-capture cells do not qualify.
inline bool anonymousKernelConstant(llvm::GlobalVariable &global) {
  using namespace llvm;
  if(!global.isConstant() || global.isExternallyInitialized() ||
      !global.hasGlobalUnnamedAddr() || !global.hasInitializer())return false;
  auto *array=dyn_cast<ArrayType>(global.getValueType());
  if(!array || !array->getElementType()->isIntegerTy(8) ||
      (!isa<ConstantDataArray>(global.getInitializer()) &&
       !isa<ConstantAggregateZero>(global.getInitializer())))return false;
  SmallVector<DIGlobalVariableExpression *,2> source;
  ebpfos::sourceGlobalDebug(global,source);
  return llvm::all_of(source,[](auto *description) {
    return description->getVariable()->getName().empty() &&
        description->getExpression()->getNumElements()==0;
  });
}
}
