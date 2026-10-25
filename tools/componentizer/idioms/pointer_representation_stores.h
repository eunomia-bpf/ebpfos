// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_pointer_storage.h"
#include "writable_scalar_arguments.h"
#include "joined_writer_offsets.h"
#include "writer_pointer_slots.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfo.h"

namespace ebpfos {
// Local iterator records also save loaded address bits. Require an exact,
// fixed stack allocation and agreeing complete source declarations of its
// mutable, unowned pointer slot. This establishes storage only: a saved value
// supplies no pointee authority, and subsequent accesses keep their ordinary
// read-graph and stock-verifier obligations.
template<class Span>
inline bool localRepresentationStorage(llvm::Value &address, uint64_t bytes, Span span) {
  using namespace llvm;
  auto *instruction=dyn_cast<Instruction>(&address);
  if(!instruction)return false;
  const auto &layout=instruction->getModule()->getDataLayout();
  int64_t offset=0;
  auto *allocation=dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(&address,offset,layout));
  auto *count=allocation ? dyn_cast<ConstantInt>(allocation->getArraySize()) : nullptr;
  if(!allocation || allocation->getAddressSpace() || !count || !count->isOne() || offset<0)return false;
  auto size=layout.getTypeAllocSize(allocation->getAllocatedType());
  if(size.isScalable() || !bytes || uint64_t(offset)>size.getFixedValue() ||
      bytes>size.getFixedValue()-uint64_t(offset))return false;
  bool described=false,valid=true;
  auto inspect=[&](DILocalVariable *variable,DIExpression *expression) {
    described=true;
    auto *type=variable ? mutableStorageType(variable->getType()) : nullptr;
    valid &= variable && !variable->getArg() && variable->getAnnotations().empty() &&
        expression && expression->getElements().empty() && type &&
        type->getSizeInBits()==size.getFixedValue()*8 &&
        span(type,uint64_t(offset),bytes);
  };
  for(auto *declaration:findDbgDeclares(allocation))
    inspect(declaration->getVariable(),declaration->getExpression());
  for(auto *declaration:findDPVDeclares(allocation))
    inspect(declaration->getVariable(),declaration->getExpression());
  // Assignment tracking replaces a stack declaration with the marker on
  // its allocation. Only the whole-object marker at that exact address is
  // a layout description; individual field assignments are not declarations.
  for(auto *assignment:at::getAssignmentMarkers(allocation))
    if(assignment->getAddress()==allocation) {
      valid &= assignment->getAddressExpression()->getElements().empty();
      inspect(assignment->getVariable(),assignment->getExpression());
    }
  for(auto *assignment:at::getDPVAssignmentMarkers(allocation))
    if(assignment->isDbgAssign() && assignment->getAddress()==allocation) {
      valid &= assignment->getAddressExpression()->getElements().empty();
      inspect(assignment->getVariable(),assignment->getExpression());
    }
  return described && valid;
}
inline bool localPointerRepresentationStorage(llvm::Value &address) {
  return localRepresentationStorage(address,8,[](llvm::DIType *type,uint64_t offset,uint64_t bytes) {
    return pointerSourceSpan(type,offset,bytes,8);
  });
}
// An ordinary full-slot copy observes address bits, without establishing an
// owned reference or pointee access. Only declared mutable, unannotated output
// pointer slots qualify; the stock verifier still checks actual writable bytes.
static inline bool pointerRepresentationStorage(llvm::Value *address) {
  using namespace llvm;
  if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace())return false;
  auto *instruction=dyn_cast<Instruction>(address);
  auto *formal=dyn_cast<Argument>(address);
  auto *module=instruction ? instruction->getModule() : formal ? formal->getParent()->getParent() : nullptr;
  if(!module)return false;
  const auto &layout=module->getDataLayout();
  if(layout.getPointerSize(0)!=8)return false;
  if(localPointerRepresentationStorage(*address))return true;
  auto destination=joinedWriterOffsets(address);
  auto *argument=destination ? destination->root : nullptr;
  if(!argument || argument->hasByValAttr() || argument->hasInAllocaAttr() ||
      argument->hasPreallocatedAttr())return false;
  // arg:nonnull constrains the output address, not its slot ownership.
  // Recover compiler-inferred object roles for layout only. Keep checking
  // exact unannotated source fields; this supplies no writable capability.
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(*argument, false, true, true)));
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
static inline bool pointerRepresentationStore(llvm::StoreInst &store) {
  auto *value=store.getValueOperand();
  return !store.isAtomic() && value->getType()->isPointerTy() &&
      !value->getType()->getPointerAddressSpace() &&
      pointerRepresentationStorage(store.getPointerOperand());
}
} // namespace ebpfos
