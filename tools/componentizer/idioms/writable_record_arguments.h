// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "../plan/koperation_result.h"
#include "numeric_pointer_reads.h"
#include "checked_pointer_reads.h"
#include "bounded_writer_offsets.h"
#include "joined_writer_offsets.h"
#include "joined_writer_arguments.h"
#include "strided_writer_offsets.h"
#include "writer_pointer_slots.h"
#include "literal_pointer_storage.h"
#include "record_representation_transfers.h"
#include "required_writer_declarations.h"
#include "user_address_values.h"
#include "incoming_address_copies.h"
#include "mutable_address_copies.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/Analysis/ValueTracking.h"
#include <functional>

namespace ebpfos {
// Storage writes cannot erase const or declared ownership/type annotations.
// Qualifiers on a pointer's pointee do not qualify the pointer slot itself.
inline unsigned mutableRecordStorageId(const BTF &image,unsigned id) {
  std::set<unsigned> seen;
  while(id && seen.insert(id).second) {
    auto *type=image.type(id);
    if(!type || image.storageTags.count({id,-1}) || btf_is_const(type) ||
        btf_is_type_tag(type))return 0;
    if(!btf_is_typedef(type) && !btf_is_volatile(type) && !btf_is_restrict(type))return id;
    id=type->type;
  }
  return 0;
}
// Numeric union alternatives share storage, not pointer authority. Reject the
// entire union if any alternative can carry an address, bitfield or opaque
// representation. No active-member assumption is needed for scalar bytes.
inline bool scalarOnlyUnionStorage(const BTF &image, unsigned id,
                                   std::set<unsigned> active = {}) {
  id = mutableRecordStorageId(image,id);
  auto *type = image.type(id);
  if (!type || !active.insert(id).second) return false;
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)) return true;
  if (btf_is_array(type))
    return scalarOnlyUnionStorage(image, btf_array(type)->type, active);
  if (!btf_is_struct(type) && !btf_is_union(type)) return false;
  for (unsigned i = 0; i < btf_vlen(type); ++i)
    if (image.storageTags.count({id,int32_t(i)}) || btf_member_bitfield_size(type, i) ||
        !scalarOnlyUnionStorage(image, btf_members(type)[i].type, active)) return false;
  return true;
}
// A byte-memory argument contract is sufficient only for closed scalar views.
// The caller must supply the entire original BTF extent. The contract grants
// no kernel identity, reference, pointee access or additional lifetime.
inline bool scalarRecordSpan(const BTF &image, unsigned id, uint64_t offset,
                             uint64_t bytes, std::set<unsigned> active = {}) {
  id = mutableRecordStorageId(image,id);
  auto *type = image.type(id);
  int64_t size = type ? btf__resolve_size(image.data, id) : -1;
  if (!bytes || size <= 0 || offset >= uint64_t(size) ||
      bytes > uint64_t(size) - offset || !active.insert(id).second) return false;
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)) return true;
  if (btf_is_union(type)) {
    if (!scalarOnlyUnionStorage(image, id)) return false;
    // At least one declared scalar view must cover the exact access, including
    // its width. Tail padding or an access crossing scalar members grants none.
    for (unsigned i = 0; i < btf_vlen(type); ++i)
      if (!image.storageTags.count({id,int32_t(i)}) &&
          scalarRecordSpan(image, btf_members(type)[i].type, offset, bytes, active)) return true;
    return false;
  }
  if (btf_is_array(type)) {
    auto *array = btf_array(type);
    int64_t width = btf__resolve_size(image.data, array->type);
    return width > 0 && offset / width < array->nelems &&
        scalarRecordSpan(image, array->type, offset % width, bytes, active);
  }
  if (!btf_is_struct(type)) return false; // No pointer representation.
  for (unsigned i = 0; i < btf_vlen(type); ++i) {
    unsigned bits = btf_member_bit_offset(type, i);
    if (image.storageTags.count({id,int32_t(i)}) || bits % 8 || btf_member_bitfield_size(type, i)) continue;
    uint64_t start = bits / 8;
    if (offset >= start && scalarRecordSpan(image, btf_members(type)[i].type,
                                           offset - start, bytes, active)) return true;
  }
  return false;
}

// A complete pointer slot can supply opaque address bits to a numeric-only
// read. Require its exact width and layout; mixed union interpretations and
// accesses crossing slots remain excluded. This never grants pointee access.
inline bool pointerRecordSpan(const BTF &image, unsigned id, uint64_t offset,
                              uint64_t bytes, std::set<unsigned> active = {}) {
  id = mutableRecordStorageId(image,id);
  auto *type = image.type(id);
  int64_t size = type ? btf__resolve_size(image.data, id) : -1;
  if (!bytes || size <= 0 || offset >= uint64_t(size) ||
      bytes > uint64_t(size) - offset || !active.insert(id).second) return false;
  if (btf_is_ptr(type)) return !offset && bytes == uint64_t(size);
  if (btf_is_array(type)) {
    auto *array = btf_array(type);
    int64_t width = btf__resolve_size(image.data, array->type);
    return width > 0 && offset / width < array->nelems &&
        pointerRecordSpan(image, array->type, offset % width, bytes, active);
  }
  if (!btf_is_struct(type)) return false;
  for (unsigned i = 0; i < btf_vlen(type); ++i) {
    unsigned bits = btf_member_bit_offset(type, i);
    if (image.storageTags.count({id,int32_t(i)}) || bits % 8 || btf_member_bitfield_size(type, i)) continue;
    uint64_t start = bits / 8;
    if (offset >= start && pointerRecordSpan(image, btf_members(type)[i].type,
                                            offset - start, bytes, active)) return true;
  }
  return false;
}

template<class ScalarSpan,class PointerSpan,class ForwardView,class NullSlotSpan>
static inline bool boundedRecordWriterView(llvm::Argument &argument, ScalarSpan scalarSpan,
                                    PointerSpan pointerSpan,ForwardView forwardView,NullSlotSpan nullSlotSpan,
                                    bool optional=false,
                                    std::function<bool(llvm::Value *)> defaultObject={},
                                    std::function<bool(uint64_t,uint64_t)> numericRepresentationSpan={},
                                    std::function<bool(uint64_t,uint64_t)> sameObjectPointerSpan={}) {
  using namespace llvm;
  if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace()) return false;
  const auto &layout = argument.getParent()->getParent()->getDataLayout();
  SmallVector<std::pair<Value *, WriterOffsets>, 16> pending{{&argument, {}}};
  DenseMap<Value *, WriterOffsets> seen;
  bool writes = false;
  auto linkSpan=[&](uint64_t offset,uint64_t bytes) {
    return pointerSpan(offset,bytes) ||
        (sameObjectPointerSpan && sameObjectPointerSpan(offset,bytes));
  };
  auto scalarInterval=[&](WriterOffsets range,uint64_t bytes,Value *address) {
    if(range.low<0 || range.high<range.low || !bytes ||
        uint64_t(range.high)>UINT64_MAX-bytes)return false;
    uint64_t span=uint64_t(range.high-range.low)+bytes;
    if(scalarSpan(range.low,span))return true;
    if(range.low==range.high)return false; // Keep the fixed-span rules below.
    // First try one continuous numeric region. Otherwise prove each reachable
    // strided access separately; intervening pointer/owned slots gain nothing.
    // A bounded compiler scan is conservative; it changes no verifier limit.
    bool covered=span<=65536 && scalarSpan(range.low,1) &&
        scalarSpan(uint64_t(range.high)+bytes-1,1);
    for(uint64_t byte=0;covered && byte<span;++byte)
      covered=scalarSpan(uint64_t(range.low)+byte,1);
    if(covered)return true;
    auto congruence=writerCongruence(address);
    auto root=congruence ? seen.find(congruence->root) : seen.end();
    return congruence && root!=seen.end() && root->second.low==root->second.high &&
        stridedWriterOffsets(range,*congruence,root->second.low,
            [&](uint64_t offset){return scalarSpan(offset,bytes);});
  };
  while (!pending.empty()) {
    auto [value, range] = pending.pop_back_val();
    int64_t offset=range.low;
    auto [found, inserted] = seen.try_emplace(value, range);
    if (!inserted) { if (!(found->second==range)) return false; continue; }
    for (Use &use : value->uses()) {
      User *user=use.getUser();
      if (isa<DbgVariableIntrinsic>(user)) continue;
      if(auto *integer=dyn_cast<PtrToIntInst>(user)) {
        if(integer->getPointerOperand()!=value || !numericAddressUses(*integer,
            [&](User &terminal,Value &bits,Use &) {
              auto *store=dyn_cast<StoreInst>(&terminal);
              if(!store || store->isAtomic() || store->getValueOperand()!=&bits ||
                  !bits.getType()->isIntegerTy() || bits.getType()->getIntegerBitWidth()>64)return false;
              auto destination=joinedWriterOffsets(store->getPointerOperand());
              if(!destination)return false;
              auto source=joinedWriterOffsets(integer->getPointerOperand());
              if(!source || destination->root!=source->root)return false;
              auto root=seen.find(destination->root);
              if(root==seen.end() || root->second.low!=root->second.high)return false;
              auto target=destination->offsets;
              return !__builtin_add_overflow(target.low,root->second.low,&target.low) &&
                  !__builtin_add_overflow(target.high,root->second.low,&target.high) &&
                  scalarInterval(target,layout.getTypeStoreSize(bits.getType()).getFixedValue(),
                      store->getPointerOperand());
            }))return false;
        // Address bits remain numeric observations. The original conversion,
        // arithmetic and store stay intact; no pointee or reference is gained.
        continue;
      }
      // Optional memory retains the source NULL observation. The stock
      // verifier still proves every original access; no non-null promise is
      // emitted. Interior/address comparisons remain outside this contract.
      if (auto *compare=dyn_cast<ICmpInst>(user)) {
        if(optional && value==&argument && range==WriterOffsets{} &&
            compare->isEquality() &&
            (isa<ConstantPointerNull>(compare->getOperand(0)) ||
             isa<ConstantPointerNull>(compare->getOperand(1))))continue;
        return false;
      }
      if(isa<PHINode>(user) || isa<SelectInst>(user)) {
        // A closed constructor may save a mixed choice of incoming in-object
        // addresses and loaded bits. That value is an observation, never an
        // access address; prove every connected record before accepting it.
        if(mutableAddressCopy(*cast<Value>(user)))continue;
        if(optional && value==&argument && range==WriterOffsets{} && defaultObject) {
          if(auto *choice=dyn_cast<SelectInst>(user)) {
            Value *other=choice->getTrueValue()==value ? choice->getFalseValue() :
                choice->getFalseValue()==value ? choice->getTrueValue() : nullptr;
            if(other && defaultObject(other)) {
              pending.push_back({choice,{}});continue;
            }
          }
        }
        auto join=joinedWriterOffsets(cast<Value>(user));
        if(!join) {
          auto alternatives=joinedWriterArguments(cast<Value>(user));
          auto *record=representationSourceRecord(&argument,false);
          if(!alternatives || alternatives->empty() || !record)return false;
          WriterOffsets next{INT64_MAX,INT64_MIN};
          for(auto [root,range]:*alternatives) {
            if(root->getParent()!=argument.getParent() ||
                representationSourceRecord(root,false)!=record)return false;
            auto known=seen.find(root);
            if(known!=seen.end() && !(known->second==WriterOffsets{}))return false;
            // Include every use of every alternative. An escape, NULL test,
            // touched owned field or unsupported access in any arm refuses
            // the entire interface, even if this invocation selects another.
            pending.push_back({root,{}});
            next.low=std::min(next.low,range.low);
            next.high=std::max(next.high,range.high);
          }
          pending.push_back({cast<Value>(user),next});continue;
        }
        auto root=seen.find(join->root);
        if(root==seen.end() || root->second.low!=root->second.high)return false;
        auto next=join->offsets;
        if(__builtin_add_overflow(next.low,root->second.low,&next.low) ||
            __builtin_add_overflow(next.high,root->second.low,&next.high))return false;
        pending.push_back({cast<Value>(user),next});continue;
      }
      if (auto *gep = dyn_cast<GetElementPtrInst>(user)) {
        auto next=range;
        if (gep->getPointerOperand()!=value || !advanceWriterOffsets(*gep,layout,next))return false;
        pending.push_back({gep,next});continue;
      }
      if (auto *cast = dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace()) return false;
        pending.push_back({cast,range});continue;
      }
      if(auto *memory=dyn_cast<MemIntrinsic>(user)) {
        auto *length=dyn_cast<ConstantInt>(memory->getLength());
        bool write=memory->getDest()==value;
        auto *transfer=dyn_cast<MemTransferInst>(memory);
        if((!write && (!transfer || transfer->getSource()!=value)) || offset<0 || !length ||
            length->getValue().getActiveBits()>64)return false;
        uint64_t bytes=length->getZExtValue();
        if(!bytes)return false;
        if(!scalarInterval(range,bytes,value)) {
          auto *fill=dyn_cast<MemSetInst>(memory);
          if(fill && boundedRecordRepresentationClear(*fill)) {
            writes|=write;continue;
          }
          if(range.low!=range.high)return false;
          // Exact same-layout, complete unowned records can preserve opaque
          // pointer/union representations. This grants no copied reference or
          // pointee access; source bounds remain an independent stock check.
          if(transfer && completeRecordRepresentationTransfer(*transfer)) {
            writes|=write;continue;
          }
          auto *constant=fill ? dyn_cast<ConstantInt>(fill->getValue()) : nullptr;
          bool zero=constant && constant->isZero();
          uint64_t pointerBytes=layout.getPointerSize(0);
          for(uint64_t byte=0;byte<bytes;) {
            if(byte>UINT64_MAX-uint64_t(offset))return false;
            uint64_t at=uint64_t(offset)+byte;
            // A zero fill may erase an entire pointer representation, just
            // like the full-slot NULL stores below. Partial slots, padding,
            // nonzero fills and transferred pointers grant no contract.
            // Erasure never discharges the caller's reference obligations.
            // Prefer a complete slot over a shorter overlapping numeric
            // union view: consuming its first bytes numerically would leave
            // an artificial partial-pointer suffix in this proof walk.
            if(zero && pointerBytes<=bytes-byte &&
                (pointerSpan(at,pointerBytes) || nullSlotSpan(at,pointerBytes))) {
              byte+=pointerBytes;continue;
            }
            if(scalarSpan(at,1)) {++byte;continue;}
            return false;
          }
        }
        // Only the destination contributes a write. Each use of this record
        // still needs declared scalar coverage; source bounds/initialization
        // are checked independently by the verifier. Preserve the transfer,
        // including overlap semantics and volatility; infer no pointer or
        // reference ownership from copied representations.
        writes|=write;continue;
      }
      if(auto *call=dyn_cast<CallBase>(user)) {
        if(auto memory=koperationMemoryAccess(*call,use)) {
          if(!scalarInterval(range,memory->bytes,value))return false;
          writes|=memory->writes;continue;
        }
        if(range.low!=range.high)return false;
        if(closedReadArgumentCall(*call,use)) {
          // A checked read-only callee consumes the exact source view. It
          // contributes no write and cannot replace the caller's real writes.
          if(!forwardView(*call,use,offset))return false;
          continue;
        }
        if(uint64_t extent=requiredByteWriterExtent(*call,use)) {
          // A required numeric span survives source-loop outlining. Cover
          // every byte in this caller's mutable scalar storage; no pointer
          // slots or qualified members acquire a writable byte view.
          if(!scalarInterval(range,extent,value))return false;
          writes=true;continue;
        }
        if(uint64_t extent=requiredWriterDeclarationExtent(*call,use)) {
          // Scalar extents need scalar storage. A mixed record also needs
          // the callee's retained exact source subobject, checked by the
          // forwarding analysis; extent alone grants no pointer-slot access.
          if(!scalarInterval(range,extent,value) && !forwardView(*call,use,offset))return false;
          writes=true;continue;
        }
        auto *formal=forwardView(*call,use,offset);
        if(!formal)return false;
        pending.push_back({formal,range});continue;
      }
      if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getValueOperand()==value && mutableAddressCopy(*value))continue;
        // Otherwise prove a link inside the same source-sized record. Preserve
        // the pointer store; neither its bits nor a later load gain pointee
        // or reference authority. Unproved external addresses, padding,
        // one-past targets and atomic pointer stores establish no writer ABI.
        if(!store->isAtomic() && store->getValueOperand()->getType()->isPointerTy() &&
            !store->getValueOperand()->getType()->getPointerAddressSpace() &&
            !store->getPointerOperand()->getType()->getPointerAddressSpace()) {
          auto source=joinedWriterOffsets(store->getValueOperand());
          auto dest=joinedWriterOffsets(store->getPointerOperand());
          auto root=source ? seen.find(source->root) : seen.end();
          if(source && dest && source->root==dest->root && root!=seen.end() &&
              root->second.low==root->second.high && root->second.low>=0) {
            auto target=dest->offsets,origin=source->offsets;
            uint64_t width=layout.getPointerSize(0);
            if(!__builtin_add_overflow(target.low,root->second.low,&target.low) &&
                !__builtin_add_overflow(target.high,root->second.low,&target.high) &&
                !__builtin_add_overflow(origin.low,root->second.low,&origin.low) &&
                !__builtin_add_overflow(origin.high,root->second.low,&origin.high) &&
                writerPointerSlots(target,store->getPointerOperand(),width,layout,linkSpan) &&
                ((origin.low==origin.high && origin.low>=0 && scalarSpan(origin.low,1)) ||
                 writerPointerSlots(origin,store->getValueOperand(),width,layout,linkSpan))) {
              // Every source target is inside this same object, including
              // bounded array selections. Preserve the address, index and
              // original store: no external reference or lifetime is gained.
              writes=true;continue;
            }
          }
        }
      }
      Value *pointer = nullptr; Type *scalar = nullptr; bool write = false;
      if (auto *load = dyn_cast<LoadInst>(user)) {
        pointer = load->getPointerOperand(); scalar = load->getType();
      } else if (auto *store = dyn_cast<StoreInst>(user)) {
        pointer = store->getPointerOperand(); scalar = store->getValueOperand()->getType(); write = true;
      } else if (auto *rmw = dyn_cast<AtomicRMWInst>(user)) {
        pointer = rmw->getPointerOperand(); scalar = rmw->getValOperand()->getType(); write = true;
      } else if (auto *cmp = dyn_cast<AtomicCmpXchgInst>(user)) {
        pointer = cmp->getPointerOperand(); scalar = cmp->getNewValOperand()->getType(); write = true;
      }
      if (pointer != value || !scalar ||
          (!scalar->isIntegerTy() && !scalar->isPointerTy()) || offset < 0) return false;
      TypeSize bytes = layout.getTypeStoreSize(scalar);
      if (bytes.isScalable()) return false;
      auto *store = dyn_cast<StoreInst>(user);
      // Exact full-slot literal stores supply no pointer capability.
      // Preserve the source write; no live reference is acquired, released or
      // transferred by this ABI. Caller reference obligations remain live,
      // independently of erasing an address representation from this storage.
      bool literalSlot = store && !store->isAtomic() &&
          literalPointerStorage(*store->getValueOperand()) &&
          writerPointerSlots(range,value,bytes.getFixedValue(),layout,
              [&](uint64_t at,uint64_t width) {
                return pointerSpan(at,width) ||
                    (numericRepresentationSpan && numericRepresentationSpan(at,width));
              });
      // An opaque numeric slot can also hold literal sentinel bits after a
      // source cast to an internal pointer view. Require the complete pointer
      // representation inside declared mutable scalar storage. No argument,
      // loaded/global address, reference, partial slot or atomic store qualifies.
      bool literalScalar = store && !store->isAtomic() && scalar->isPointerTy() &&
          bytes.getFixedValue()==layout.getPointerSize(0) &&
          literalPointerStorage(*store->getValueOperand()) &&
          scalarInterval(range,bytes.getFixedValue(),value);
      auto *literal=store ? dyn_cast<Constant>(store->getValueOperand()) : nullptr;
      bool nullSlot=store && !store->isAtomic() && literal && literal->isNullValue() &&
          writerPointerSlots(range,value,bytes.getFixedValue(),layout,nullSlotSpan);
      literalSlot|=nullSlot;
      // Loaded bits and closed argument observations retain their original
      // stores. The writable slot does not consume an incoming reference or
      // establish a type/lifetime for any subsequent pointer interpretation.
      bool copiedSlot = store && !store->isAtomic() && scalar->isPointerTy() &&
          writerPointerSlots(range,value,bytes.getFixedValue(),layout,
              [&](uint64_t at,uint64_t width) {return pointerSpan(at,width) ||
                  (numericRepresentationSpan && numericRepresentationSpan(at,width));}) &&
          (loadedPointerRepresentation(*store->getValueOperand()) ||
           checkedReadAddressRepresentation(*store->getValueOperand()) ||
           argumentPointerRepresentation(*store->getValueOperand()) ||
           incomingAddressCopyValue(*store->getValueOperand()) ||
           mutableAddressCopy(*store->getValueOperand()));
      // A closed incoming argument can contribute only address bits. Require
      // a complete unowned slot and all numeric uses of that argument; a live
      // dereference, explicit ownership, atomic or partial store still fails.
      bool numericArgumentSlot = store && !store->isAtomic() && scalar->isPointerTy() &&
          numericRepresentationSpan && writerPointerSlots(range,value,bytes.getFixedValue(),layout,numericRepresentationSpan) &&
          argumentPointerRepresentation(*store->getValueOperand());
      // Compare a complete unowned address slot as integer bits only when
      // every use stays numeric. A separate read span allows this observation
      // without permitting live pointer stores or checked pointee accesses.
      // Reconstructing/dereferencing an address,
      // unknown calls and escapes establish no writer contract. Caller
      // reference obligations and typed pointer spills remain stock checks.
      auto *read=dyn_cast<LoadInst>(user);
      bool numericSlotRead=read && !read->isAtomic() && scalar->isIntegerTy() &&
          range.low==range.high &&
          (pointerSpan(offset,bytes.getFixedValue()) ||
           (numericRepresentationSpan && numericRepresentationSpan(offset,bytes.getFixedValue()))) &&
          numericAddressUses(*read);
      auto *exchange=dyn_cast<AtomicRMWInst>(user);
      // The checked exchange observes complete unowned address bits, like
      // numeric slot reads. Scalar-only writers keep that storage view;
      // neither the old word nor the stored bits gain pointee authority.
      bool numericExchange=exchange && exchange->getOperation()==AtomicRMWInst::Xchg &&
          scalar->isIntegerTy(64) && exchange->getMetadata("ebpfos.pointer.representation.exchange") &&
          writerPointerSlots(range,value,8,layout,
              [&](uint64_t at,uint64_t width) {return pointerSpan(at,width) ||
                  (numericRepresentationSpan && numericRepresentationSpan(at,width));}) && numericAddressUses(*exchange);
      auto *userCopy=store ? store->getMetadata("ebpfos.user.address.copy") : nullptr;
      auto *userType=userCopy && userCopy->getNumOperands()==1 ?
          dyn_cast_or_null<DIDerivedType>(userCopy->getOperand(0)) : nullptr;
      bool numericUserCopy=store && !store->isAtomic() && scalar->isIntegerTy(64) &&
          userAddressType(userType)==userType && userType &&
          userAddressStorage(value,userType);
      if (scalar->isPointerTy()) {
        auto *load = dyn_cast<LoadInst>(user);
        bool numericRead=load && !load->isAtomic() && numericPointerRead(*load) &&
            writerPointerSlots(range,value,bytes.getFixedValue(),layout,
                [&](uint64_t at,uint64_t width) {return pointerSpan(at,width) ||
                    (numericRepresentationSpan && numericRepresentationSpan(at,width));});
        // Only numeric representations can use a bounded slot sequence.
        // A checked pointee-read graph keeps its existing fixed-slot rule.
        bool checkedRead=load && !load->isAtomic() && range.low==range.high &&
            checkedPointerRead(*load) &&
            (pointerSpan(offset,bytes.getFixedValue()) ||
             (numericRepresentationSpan && numericRepresentationSpan(offset,bytes.getFixedValue())));
        auto *userInput=store ? dyn_cast<Argument>(store->getValueOperand()) : nullptr;
        bool userCopy=userInput && userAddressArgument(*userInput) &&
            userAddressStorage(value,userAddressType(scalarArgumentSource(*userInput)));
        if(!literalSlot && !literalScalar && !copiedSlot && !numericArgumentSlot && !numericRead && !checkedRead && !userCopy)return false;
      } else if (!literalSlot && !numericSlotRead && !numericExchange && !numericUserCopy && !scalarInterval(range, bytes.getFixedValue(),value)) {
        if(range.low!=range.high)return false;
        // LLVM combines adjacent scalar fields into integer accesses. Prove
        // the original byte span without splitting the operation: each byte
        // must be declared scalar storage. Padding, pointer representations,
        // const and tagged source fields remain excluded by scalarSpan. This
        // also preserves volatile/atomic width and ordering exactly.
        uint64_t width=bytes.getFixedValue();
        if(!width || width>8)return false;
        for(uint64_t byte=0;byte<width;++byte)
          if(!scalarSpan(uint64_t(offset)+byte,1))return false;
      }
      writes |= write;
    }
  }
  return writes;
}
template<class ScalarSpan,class PointerSpan,class ForwardView>
static inline bool boundedRecordWriterView(llvm::Argument &argument,ScalarSpan scalarSpan,
                                    PointerSpan pointerSpan,ForwardView forwardView) {
  return boundedRecordWriterView(argument,scalarSpan,pointerSpan,forwardView,
      [](uint64_t,uint64_t){return false;});
}
template<class ScalarSpan,class PointerSpan>
static inline bool boundedRecordWriterView(llvm::Argument &argument,ScalarSpan scalarSpan,
                                    PointerSpan pointerSpan) {
  return boundedRecordWriterView(argument,scalarSpan,pointerSpan,
      [](llvm::CallBase &,llvm::Use &,int64_t)->llvm::Argument * {return nullptr;});
}
inline bool boundedRecordWriter(llvm::Argument &argument, const BTF &image,
                                unsigned record) {
  return boundedRecordWriterView(argument,
      [&](uint64_t offset,uint64_t bytes) {return scalarRecordSpan(image,record,offset,bytes);},
      [&](uint64_t offset,uint64_t bytes) {return pointerRecordSpan(image,record,offset,bytes);});
}
} // namespace ebpfos
