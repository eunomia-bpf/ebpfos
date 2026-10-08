// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_pointer_storage.h"
#include "writable_scalar_arguments.h"
#include "llvm/Analysis/ValueTracking.h"

namespace ebpfos {
// An ordinary full-slot copy observes address bits, without establishing an
// owned reference or pointee access. Only declared mutable, unannotated output
// pointer slots qualify; the stock verifier still checks actual writable bytes.
inline bool pointerRepresentationStore(llvm::StoreInst &store) {
  using namespace llvm;
  auto *value=store.getValueOperand();
  auto *address=store.getPointerOperand();
  if(store.isAtomic() || !value->getType()->isPointerTy() ||
      value->getType()->getPointerAddressSpace() || address->getType()->getPointerAddressSpace())return false;
  const auto &layout=store.getModule()->getDataLayout();
  if(layout.getPointerSize(0)!=8)return false;
  int64_t offset=0;
  auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(address,offset,layout));
  if(!argument || offset<0 || argument->hasByValAttr() || argument->hasInAllocaAttr() ||
      argument->hasPreallocatedAttr())return false;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(*argument)));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() || pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=64)return false;
  return pointerSourceSpan(pointer->getBaseType(),uint64_t(offset),8,8);
}
} // namespace ebpfos
