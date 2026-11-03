// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DataLayout.h"
#include "llvm/IR/DerivedTypes.h"

namespace ebpfos {
// Clang can split an array initializer into a packed record containing its
// nonzero prefix and zero-filled tail. Compare the contiguous element runs,
// preserving each element's existing type check, including pointer slots.
// The caller checks the complete native array's extent first.
template<class ElementMatches>
bool arrayStorageSegments(llvm::Type *physical,const llvm::DataLayout &layout,
    uint64_t elementBytes,ElementMatches matchesElement) {
  using namespace llvm;
  if(!elementBytes || !physical->isSized())return false;
  auto bytes=layout.getTypeAllocSize(physical);
  if(bytes.isScalable() || bytes.getFixedValue()%elementBytes)return false;
  if(!bytes.getFixedValue())return true;
  if(bytes.getFixedValue()==elementBytes && matchesElement(physical))return true;
  if(auto *array=dyn_cast<ArrayType>(physical))
    return arrayStorageSegments(array->getElementType(),layout,elementBytes,matchesElement);
  auto *record=dyn_cast<StructType>(physical);
  if(!record || record->isOpaque())return false;
  auto *storage=layout.getStructLayout(record);uint64_t offset=0;
  for(unsigned i=0;i<record->getNumElements();++i) {
    auto *field=record->getElementType(i);
    if(storage->getElementOffset(i)!=offset ||
        !arrayStorageSegments(field,layout,elementBytes,matchesElement))return false;
    offset+=layout.getTypeAllocSize(field).getFixedValue();
  }
  return offset==bytes.getFixedValue();
}
} // namespace ebpfos
