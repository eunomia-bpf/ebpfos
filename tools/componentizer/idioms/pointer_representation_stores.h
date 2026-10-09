// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_pointer_storage.h"
#include "writable_scalar_arguments.h"
#include "joined_writer_offsets.h"
#include "writer_pointer_slots.h"
#include "llvm/Analysis/ValueTracking.h"

namespace ebpfos {
// An ordinary full-slot copy observes address bits, without establishing an
// owned reference or pointee access. Only declared mutable, unannotated output
// pointer slots qualify; the stock verifier still checks actual writable bytes.
inline bool pointerRepresentationStorage(llvm::Value *address) {
  using namespace llvm;
  if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace())return false;
  auto *instruction=dyn_cast<Instruction>(address);
  auto *formal=dyn_cast<Argument>(address);
  auto *module=instruction ? instruction->getModule() : formal ? formal->getParent()->getParent() : nullptr;
  if(!module)return false;
  const auto &layout=module->getDataLayout();
  if(layout.getPointerSize(0)!=8)return false;
  auto destination=joinedWriterOffsets(address);
  auto *argument=destination ? destination->root : nullptr;
  if(!argument || argument->hasByValAttr() || argument->hasInAllocaAttr() ||
      argument->hasPreallocatedAttr())return false;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(*argument)));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() || pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=64)return false;
  // A bounded array copy must touch a complete unowned slot for every
  // possible index. This proves storage only; retain the index, the store
  // (including volatility), and the caller's lifetime obligations.
  return writerPointerSlots(destination->offsets,address,8,layout,
      [&](uint64_t offset,uint64_t bytes) {
        return pointerSourceSpan(pointer->getBaseType(),offset,bytes,8);
      });
}
inline bool pointerRepresentationStore(llvm::StoreInst &store) {
  auto *value=store.getValueOperand();
  return !store.isAtomic() && value->getType()->isPointerTy() &&
      !value->getType()->getPointerAddressSpace() &&
      pointerRepresentationStorage(store.getPointerOperand());
}
} // namespace ebpfos
