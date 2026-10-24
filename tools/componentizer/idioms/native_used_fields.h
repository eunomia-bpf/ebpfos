// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_set/pointer_argument_layout.h"
#include "checked_address_identity.h"
#include "numeric_address_uses.h"
#include "native_inlined_object_view.h"
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/ADT/DenseSet.h>
#include <llvm/IR/Operator.h>

namespace ebpfos {
// Layout compatibility is an obligation of the offsets actually embedded in
// this body. A changed, unused embedded child need not forbid an unchanged
// field. Match field identity, offset, width and complete leaf layout; neither
// total size nor a nominal record name alone proves an access compatible.
// Only an entry ABI audit can compare different outer object extents. Object
// capability inference keeps its original equal-extent requirement. Every
// accessed field still matches in identity, offset, width and complete type,
// and must fit in both source and native objects.
inline bool nativeFieldRange(ImageTypes &types,unsigned id,llvm::DIType *source,
                             uint64_t offset,uint64_t bytes,bool entryABI=false,
                             bool pointerCell=false) {
 using namespace llvm;
 if(!source || !bytes)return false;
 auto *native=types.image.type(id);if(!native)return false;
 // Aggregate layout matching intentionally compares stored pointer targets
 // nominally. A pointer-valued access must instead reach its actual pointer
 // leaf and compare the complete target layout before its uses can be kept.
 // Integer cells cannot acquire a pointer interpretation through this rule.
 if(pointerCell && btf_is_ptr(native)) {
  auto *pointer=dyn_cast<DIDerivedType>(source);
  if(offset || bytes!=8 || !pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      pointer->getDWARFAddressSpace() || !pointer->getAnnotations().empty())return false;
  return objectParameterLayout(types,id,source) && types.describes(id,source);
 }
 if(!pointerCell && objectParameterLayout(types,id,source)) {
  int64_t size=btf__resolve_size(types.image.data,id);
  return size>0 && offset<=uint64_t(size) && bytes<=uint64_t(size)-offset;
 }
 auto *derived=dyn_cast<DIDerivedType>(source);
 if(btf_is_typedef(native))return nativeFieldRange(types,native->type,
     derived && derived->getTag()==dwarf::DW_TAG_typedef ? derived->getBaseType():source,
     offset,bytes,entryABI,pointerCell);
 if(derived && derived->getTag()==dwarf::DW_TAG_typedef)
  return nativeFieldRange(types,id,derived->getBaseType(),offset,bytes,entryABI,pointerCell);
 if(btf_is_const(native) || btf_is_volatile(native) || btf_is_restrict(native)) {
  unsigned tag=btf_is_const(native) ? dwarf::DW_TAG_const_type :
      btf_is_volatile(native) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
  return derived && derived->getTag()==tag && derived->getAnnotations().empty() &&
      nativeFieldRange(types,native->type,derived->getBaseType(),offset,bytes,entryABI,pointerCell);
 }
 // Unions keep their complete existing comparison.
 // A partial bitfield storage unit can include a newly added or moved field.
 auto *record=dyn_cast<DICompositeType>(source);
 if(!btf_is_struct(native) || !record || record->getTag()!=dwarf::DW_TAG_structure_type ||
     record->isForwardDecl() || !record->getAnnotations().empty() ||
     record->getName()!=types.image.name(id) || !native->size ||
     (!entryABI && record->getSizeInBits()!=uint64_t(native->size)*8) ||
     !record->getSizeInBits() || record->getSizeInBits()%8 ||
     offset>record->getSizeInBits()/8 || bytes>record->getSizeInBits()/8-offset ||
     offset>native->size || bytes>native->size-offset)return false;
 for(auto *element:record->getElements()) {
  auto *member=dyn_cast<DIDerivedType>(element);
  if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
      member->isBitField() || !member->getAnnotations().empty() ||
      member->getOffsetInBits()%8 || member->getSizeInBits()%8)continue;
  uint64_t start=member->getOffsetInBits()/8,size=member->getSizeInBits()/8;
  if(offset<start || offset-start>size || bytes>size-(offset-start))continue;
  for(unsigned i=0;i<btf_vlen(native);++i) {
   auto field=btf_members(native)[i];
   if(member->getName()!=btf__name_by_offset(types.image.data,field.name_off) ||
       member->getOffsetInBits()!=btf_member_bit_offset(native,i) ||
       btf_member_bitfield_size(native,i) ||
       btf__resolve_size(types.image.data,field.type)!=int64_t(size))continue;
   return nativeFieldRange(types,field.type,member->getBaseType(),offset-start,bytes,entryABI,pointerCell);
  }
 }
 return false;
}

// Compatibility audit: no debug type, attribute, instruction or contract is
// rewritten. Only constant in-object addresses, scalar accesses and checked
// native forwarding are supported. Entry ABI checks can also retain complete
// pointer fields with matching leaf layouts. Pointer escapes, dynamic offsets,
// bulk operations and merged address origins retain their existing refusal.
// The body is still verified with the actual image's BTF and writer authority.
inline bool nativeUsedFieldValue(ImageTypes &types,unsigned id,llvm::DIType *source,
                                 const llvm::Value &input,bool numericObservations=false,
                                 bool entryABI=false) {
 using namespace llvm;
 auto *pointer=types.image.type(types.image.strip(id));
 auto representation=[](Type *type) {
  return type->isIntegerTy(64) || (type->isPointerTy() && !type->getPointerAddressSpace());
 };
 if(!representation(input.getType()) || !pointer || !btf_is_ptr(pointer) ||
     !objectParameterLayout(types,id,source,true))return false;
 while(auto *alias=dyn_cast_or_null<DIDerivedType>(source)) {
  if(alias->getTag()!=dwarf::DW_TAG_typedef)break;
  source=alias->getBaseType();
 }
 auto *description=dyn_cast_or_null<DIDerivedType>(source);
 if(!description || description->getTag()!=dwarf::DW_TAG_pointer_type)return false;
 source=description->getBaseType();
 DIType *unqualified=source;
 while(auto *alias=dyn_cast_or_null<DIDerivedType>(unqualified)) {
  auto tag=alias->getTag();
  if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
      tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
  unqualified=alias->getBaseType();
 }
 if(auto *record=dyn_cast_or_null<DICompositeType>(unqualified);record && record->isForwardDecl()) {
  if(auto *complete=nativeInlinedObjectView(types,id,input))source=complete;
 }
 unsigned object=pointer->type;
 int64_t extent=btf__resolve_size(types.image.data,object);
 if(extent<=0)return false;
 struct State {const Value *value;uint64_t offset;SmallVector<const Function *,8> calls;};
 SmallVector<const Function *,8> calls;
 if(auto *argument=dyn_cast<Argument>(&input))calls.push_back(argument->getParent());
 SmallVector<State,16> pending{{&input,0,calls}};
 DenseSet<std::pair<const Value *,uint64_t>> seen;
 for(unsigned i=0;i<pending.size();++i) {
  auto state=pending[i];auto *value=state.value;uint64_t offset=state.offset;
  if(!seen.insert({value,offset}).second)continue;
  // The complete address may be observed as bits, including at an already
  // checked native scalar boundary. Its closed numeric graph embeds no
  // pointee offsets and acquires no pointer capability. Interior addresses
  // still need their ordinary field-layout proof.
  if(numericObservations && !offset && value->getType()->isIntegerTy(64) &&
      numericAddressUses(*const_cast<Value *>(value)))continue;
  for(const Use &use:value->uses()) {
   auto *user=use.getUser();
   if(isa<DbgInfoIntrinsic>(user))continue;
   if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
    APInt delta(types.layout.getIndexTypeSizeInBits(gep->getType()),0);
    if(gep->getPointerOperand()!=value || !gep->accumulateConstantOffset(types.layout,delta) ||
        !delta.isSignedIntN(64))return false;
    int64_t next=0;
    if(__builtin_add_overflow(int64_t(offset),delta.getSExtValue(),&next) ||
        next<0 || next>extent)return false;
    pending.push_back({gep,uint64_t(next),state.calls});continue;
   }
   if(auto *load=dyn_cast<LoadInst>(user)) {
    bool pointer=entryABI && load->getType()->isPointerTy() &&
        !load->getType()->getPointerAddressSpace();
    if(load->getPointerOperand()!=value || !(load->getType()->isIntegerTy() || pointer))return false;
    auto width=types.layout.getTypeStoreSize(load->getType());
    if(width.isScalable() || !nativeFieldRange(types,object,source,offset,width.getFixedValue(),entryABI,pointer))return false;
    continue;
   }
   if(auto *store=dyn_cast<StoreInst>(user)) {
    auto *stored=store->getValueOperand();
    bool pointer=entryABI && stored->getType()->isPointerTy() &&
        !stored->getType()->getPointerAddressSpace();
    if(store->getPointerOperand()!=value || store->getValueOperand()==value ||
        !(stored->getType()->isIntegerTy() || pointer))return false;
    auto width=types.layout.getTypeStoreSize(store->getValueOperand()->getType());
    if(width.isScalable() || !nativeFieldRange(types,object,source,offset,width.getFixedValue(),entryABI,pointer))return false;
    continue;
   }
   if(auto *call=dyn_cast<CallBase>(user)) {
    if(ebpfos::addressDependencyInput(const_cast<CallBase *>(call))==value) {
     pending.push_back({call,offset,state.calls});continue;
    }
    if(!call->isArgOperand(&use))return false;
    unsigned index=call->getArgOperandNo(&use);
    auto *callee=call->getCalledFunction();
    if(callee && !callee->isDeclaration() && !callee->isVarArg() &&
        index<callee->arg_size() && !call->hasOperandBundles()) {
     for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,
         Attribute::InAlloca,Attribute::Preallocated})
      if(call->paramHasAttr(index,kind) || callee->hasParamAttribute(index,kind))return false;
     if(is_contained(state.calls,callee))return false;
     auto stack=state.calls;stack.push_back(callee);
     pending.push_back({callee->getArg(index),offset,std::move(stack)});continue;
    }
    if(offset || !value->getType()->isPointerTy() ||
        !native_set::checkedNativePointerArgument(types,id,*call,index))return false;
    continue;
   }
   if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality())continue;
   bool cast=isa<BitCastInst>(user)||isa<IntToPtrInst>(user)||isa<PtrToIntInst>(user);
   if(!(cast||isa<FreezeInst>(user)) || !representation(user->getType()))return false;
   pending.push_back({user,offset,state.calls});
  }
 }
 return true;
}
inline bool nativeUsedFieldLayout(ImageTypes &types,unsigned id,llvm::DIType *source,
                                  const llvm::Argument &argument,bool numericObservations=false,
                                  bool entryABI=false) {
 if(argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
     argument.hasAttribute(llvm::Attribute::ByRef) || argument.hasPreallocatedAttr())return false;
 // An address word stays an integer through this audit. It is already part
 // of the compiler's checked physical ABI; no scalar is promoted to a typed
 // pointer, extent, trust or lifetime fact.
 if(!argument.getType()->isPointerTy() &&
     !(argument.getType()->isIntegerTy(64) && argument.getParent()->getAttributes().
         hasParamAttr(argument.getArgNo(),"ebpfos.address.word")))return false;
 // ABI comparison can retain numeric observations of the original register.
 // Object inference uses the stricter default: observed address bits cannot
 // establish a typed-object capability.
 return nativeUsedFieldValue(types,id,source,argument,numericObservations,entryABI);
}
}
