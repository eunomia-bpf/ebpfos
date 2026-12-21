// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "scalar_write_region.h"
#include "llvm/ADT/STLFunctionalExtras.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include <set>

namespace ebpfos {
// A bulk operation may span several fields. Its individual BPF accesses must
// still fit the actual BTF members. These are layout cuts, not a pointer,
// extent, stored-value, lifetime or write-authority proof.
inline bool memoryFieldCuts(const BTF &image,unsigned id,uint64_t base,
    uint64_t begin,uint64_t end,std::set<uint64_t> &cuts,unsigned depth=0) {
  if(depth>64)return false;
  id=image.strip(id,false);auto *type=image.type(id);
  int64_t size=type ? btf__resolve_size(image.data,id):-1;
  if(!type || btf_is_type_tag(type) || size<=0 ||
      uint64_t(size)>UINT64_MAX-base)return false;
  uint64_t limit=base+size;
  if(limit<=begin || base>=end)return true;
  if(base>begin)cuts.insert(base-begin);
  if(limit<end)cuts.insert(limit-begin);
  if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type) ||
      btf_is_ptr(type))return true;
  if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t stride=btf__resolve_size(image.data,array->type);
    if(stride<=0 || !array->nelems)return false;
    // Scalar arrays are one verifier-visible member span. Arrays of records
    // retain the boundaries of each intersecting element, without scanning
    // elements outside this particular fixed transfer.
    if(scalarArrayElements(image,array->type))return true;
    uint64_t first=begin>base ? (begin-base)/stride:0;
    uint64_t last=std::min<uint64_t>(array->nelems,(end-base-1)/stride+1);
    for(uint64_t i=first;i<last;++i)
      if(!memoryFieldCuts(image,array->type,base+i*stride,begin,end,cuts,depth+1))return false;
    return true;
  }
  if(!btf_is_struct(type) && !btf_is_union(type))return false;
  for(unsigned i=0;i<btf_vlen(type);++i) {
    auto member=btf_members(type)[i];uint64_t offset=btf_member_bit_offset(type,i);
    int64_t bytes=btf__resolve_size(image.data,member.type);
    if(offset/8>uint64_t(size))return false;
    uint64_t start=base+offset/8;
    unsigned bits=btf_member_bitfield_size(type,i);
    if(start>=end)continue;
    if(bits) {
      if(start+(offset%8+bits+7)/8<=begin)continue;
      return false;
    }
    if(bytes>0 && start+uint64_t(bytes)<=begin)continue;
    if(bits || offset%8 || bytes<=0)return false;
    if(uint64_t(bytes)>uint64_t(size) || offset/8>uint64_t(size)-bytes)return false;
    if(!memoryFieldCuts(image,member.type,start,begin,end,cuts,depth+1))return false;
  }
  return true;
}

template<class Describe>
inline unsigned lowerFieldMemoryCopies(llvm::Function &function,
    ImageTypes &types,Describe describe) {
  using namespace llvm;
  SmallVector<MemTransferInst *,8> operations;
  for(Instruction &instruction:instructions(function))
    if(auto *memory=dyn_cast<MemTransferInst>(&instruction))operations.push_back(memory);
  unsigned lowered=0;
  for(auto *memory:operations) {
    auto *length=dyn_cast<ConstantInt>(memory->getLength());
    auto *transfer=memory;
    if(memory->isVolatile() || !length || length->isZero() ||
        length->getValue().ugt(128*8) || memory->getDestAddressSpace() ||
        (transfer && transfer->getSourceAddressSpace()))continue;
    uint64_t bytes=length->getZExtValue();std::set<uint64_t> cuts{0,bytes};
    bool known=false,valid=true;
    auto locate=[&](Value *pointer) {
      auto object=describe(pointer);if(!object)return;
      int64_t size=btf__resolve_size(types.image.data,object->object);
      if(object->offset<0 || size<=0 || uint64_t(object->offset)>uint64_t(size) ||
          bytes>uint64_t(size)-object->offset) {valid=false;return;}
      known=true;
      valid &= memoryFieldCuts(types.image,object->object,0,object->offset,
          uint64_t(object->offset)+bytes,cuts);
    };
    locate(memory->getRawDest());
    if(transfer)locate(transfer->getRawSource());
    if(!known || !valid || cuts.size()==2)continue;
    // A field boundary can start an odd distance into a stack record.
    // Choose a natural width at both stack endpoints before the individual
    // accesses become volatile. Keep the original cuts and transfer order.
    SmallVector<Align,2> stack;
    auto stackEndpoint=[&](Value *ptr,MaybeAlign alignment) {
      int64_t displacement;
      auto *slot=dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(
          ptr,displacement,types.layout));
      if(slot)stack.push_back(std::max(alignment.valueOrOne(),
                                      commonAlignment(slot->getAlign(),displacement)));
    };
    stackEndpoint(memory->getRawDest(),memory->getDestAlign());
    stackEndpoint(transfer->getRawSource(),transfer->getSourceAlign());
    struct Piece {uint64_t offset;unsigned bytes;};SmallVector<Piece,16> pieces;
    for(auto point=cuts.begin(),next=std::next(point);next!=cuts.end();++point,++next) {
      uint64_t offset=*point;
      while(offset<*next) {
        unsigned width=8;
        for(Align base:stack)
          width=std::min<uint64_t>(width,commonAlignment(base,offset).value());
        while(width>*next-offset)width/=2;
        pieces.push_back({offset,width});offset+=width;
      }
    }
    IRBuilder<> ir(memory);ir.SetCurrentDebugLocation(memory->getDebugLoc());
    auto address=[&](Value *base,uint64_t offset) {
      return offset ? ir.CreateGEP(ir.getInt8Ty(),base,ir.getInt64(offset)):base;
    };
    SmallVector<Value *,16> saved;
    auto read=[&](Piece piece) -> Value * {
      auto *value=ir.CreateLoad(ir.getIntNTy(piece.bytes*8),
          address(transfer->getRawSource(),piece.offset));
      value->setAlignment(commonAlignment(transfer->getSourceAlign().valueOrOne(),piece.offset));
      // As with source field-width retention, prevent LLVM from recombining
      // these chosen accesses across a member boundary. No fence, atomicity
      // or memory capability is introduced. Volatile/atomic source transfers
      // were excluded above, and every copied byte remains identical.
      value->setVolatile(true);return value;
    };
    bool moving=isa<MemMoveInst>(memory);
    if(moving)for(auto piece:pieces)saved.push_back(read(piece));
    for(unsigned i=0;i<pieces.size();++i) {
      auto piece=pieces[i];Value *value=nullptr;
      value=moving ? saved[i]:read(piece);
      auto *store=ir.CreateStore(value,address(memory->getRawDest(),piece.offset));
      store->setAlignment(commonAlignment(memory->getDestAlign().valueOrOne(),piece.offset));
      store->setVolatile(true);
      if(auto *owner=memory->getMetadata("ebpfos.source.write.function"))
        store->setMetadata("ebpfos.source.write.function",owner);
    }
    memory->eraseFromParent();++lowered;
  }
  return lowered;
}
} // namespace ebpfos
