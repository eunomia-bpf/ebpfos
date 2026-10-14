// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/global_read_address_cells.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Operator.h"

namespace ebpfos::native_set {
// Compare the source layout along a read, including every enclosing
// member's name/offset/extent. Unread pointer fields supply no capability and
// their pointee prototypes are not part of this read interface.
inline bool scalarReadRegion(ebpfos::ImageTypes &types, unsigned id,
    llvm::DIType *source, uint64_t offset, unsigned bits, bool pointerPresence=false, bool recordValue=false) {
  using namespace llvm;
  auto *native=types.image.type(id);
  if(!native || !source || !bits || bits%8)return false;
  int64_t bytes=btf__resolve_size(types.image.data,id);
  if(bytes<=0 || offset>=uint64_t(bytes) || bits/8>uint64_t(bytes)-offset)return false;
  if(btf_is_typedef(native) || btf_is_const(native) || btf_is_volatile(native) ||
     btf_is_restrict(native)) {
    auto *derived=dyn_cast<DIDerivedType>(source);
    unsigned tag=btf_is_typedef(native) ? dwarf::DW_TAG_typedef :
        btf_is_const(native) ? dwarf::DW_TAG_const_type :
        btf_is_volatile(native) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
    return derived && derived->getTag()==tag && derived->getAnnotations().empty() &&
        (!btf_is_typedef(native) || derived->getName()==types.image.name(id)) &&
        scalarReadRegion(types,native->type,derived->getBaseType(),offset,bits,pointerPresence,recordValue);
  }
  // Reading a complete pointer cell only to compare it with NULL observes
  // presence, not a callable value or a pointee capability. Preserve the
  // native pointer type and load. A record read additionally checks its graph.
  if(btf_is_ptr(native)) {
    auto *pointer=dyn_cast<DIDerivedType>(source);
    if(!pointerPresence || offset || bits!=64 || bytes!=8 || !pointer ||
        pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getSizeInBits()!=64 ||
        pointer->getDWARFAddressSpace())return false;
    if(!recordValue)return pointer->getAnnotations().empty();
    // Preserve every source pointer tag. The existing complete-graph matcher
    // compares them to the native tags; an unrelated annotation is not a tag.
    if(pointer->getAnnotations().size()!=ImageTypes::pointerTags(pointer).size())return false;
    // A dereferenced record value needs its complete declared pointee graph.
    // Presence-only observations do not import that graph. Opaque and code
    // pointers cannot acquire an object interface through this rule.
    auto *pointee=types.image.type(types.image.strip(native->type));
    return pointee && btf_is_struct(pointee) && types.describes(id,source);
  }
  if(btf_is_int(native) || btf_is_enum(native) || btf_is_enum64(native))
    return !pointerPresence && !offset && bits==uint64_t(bytes)*8 && types.describes(id,source);
  auto *record=dyn_cast<DICompositeType>(source);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty() ||
     record->getSizeInBits()!=uint64_t(bytes)*8)return false;
  if(btf_is_array(native)) {
    if(record->getTag()!=dwarf::DW_TAG_array_type || record->getElements().size()!=1)return false;
    auto *range=dyn_cast<DISubrange>(record->getElements()[0]);
    auto *count=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
    auto *array=btf_array(native);int64_t element=btf__resolve_size(types.image.data,array->type);
    if(!count || !count->getValue().isIntN(32) || count->getZExtValue()!=array->nelems || element<=0)return false;
    while(bits) {
      unsigned part=std::min<uint64_t>(bits,(uint64_t(element)-offset%element)*8);
      if(!scalarReadRegion(types,array->type,record->getBaseType(),offset%element,part,pointerPresence,recordValue))return false;
      offset+=part/8;bits-=part;
    }
    return true;
  }
  if(btf_is_union(native)) {
    if(record->getTag()!=dwarf::DW_TAG_union_type || record->getName()!=types.image.name(id))return false;
    SmallVector<DIDerivedType *,8> alternatives;
    for(DINode *node:record->getElements())
      if(auto *member=dyn_cast<DIDerivedType>(node))
        if(member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember())alternatives.push_back(member);
    if(alternatives.size()!=btf_vlen(native))return false;
    bool covered=false;
    for(unsigned i=0;i<alternatives.size();++i) {
      auto *member=alternatives[i];auto field=btf_members(native)[i];
      int64_t length=btf__resolve_size(types.image.data,field.type);
      if(length<0 || btf_member_bitfield_size(native,i) || member->isBitField() ||
         !member->getAnnotations().empty() || member->getOffsetInBits() || btf_member_bit_offset(native,i) ||
         member->getName()!=btf__name_by_offset(types.image.data,field.name_off) ||
         member->getSizeInBits()!=uint64_t(length)*8)return false;
      if(offset>=uint64_t(length))continue;
      if(bits/8>uint64_t(length)-offset ||
         !scalarReadRegion(types,field.type,member->getBaseType(),offset,bits,pointerPresence,recordValue))return false;
      covered=true;
    }
    return covered;
  }
  if(!btf_is_struct(native) || record->getTag()!=dwarf::DW_TAG_structure_type ||
     record->getName()!=types.image.name(id))return false;
  SmallVector<DIDerivedType *,16> members;
  for(DINode *node:record->getElements())
    if(auto *member=dyn_cast<DIDerivedType>(node))
      if(member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember())members.push_back(member);
  if(members.size()!=btf_vlen(native))return false;
  unsigned selected=members.size();
  for(unsigned i=0;i<members.size();++i) {
    auto *member=members[i];auto field=btf_members(native)[i];
    unsigned width=btf_member_bitfield_size(native,i);
    int64_t size=btf__resolve_size(types.image.data,field.type);
    uint64_t start=member->getOffsetInBits(),length=member->getSizeInBits(),position=offset*8;
    if(size<0 || member->getName()!=btf__name_by_offset(types.image.data,field.name_off) ||
       start!=btf_member_bit_offset(native,i) || length!=(width ? width : uint64_t(size)*8))return false;
    bool overlaps=start<=position ? position-start<length : start-position<bits;
    if(!overlaps)continue;
    if(selected!=members.size() || position<start || bits>length-(position-start) ||
       width || member->isBitField() || !member->getAnnotations().empty() || start%8)return false;
    selected=i;
  }
  return selected!=members.size() && scalarReadRegion(types,btf_members(native)[selected].type,
      members[selected]->getBaseType(),offset-members[selected]->getOffsetInBits()/8,bits,pointerPresence,recordValue);
}
inline llvm::SmallPtrSet<const btf_type *,16> persistentGlobalVariables(
    ebpfos::ImageTypes &types) {
  llvm::SmallPtrSet<const btf_type *,16> allocated;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *section=types.image.type(id);
    if(!btf_is_datasec(section))continue;
    std::string sectionName=types.image.name(id);
    llvm::StringRef name(sectionName);
    if(name.starts_with(".init") || name.starts_with(".exit") || name.contains("percpu"))continue;
    for(unsigned i=0;i<btf_vlen(section);++i)
      allocated.insert(types.image.type(btf_var_secinfos(section)[i].type));
  }
  return allocated;
}
// Shared allocation/layout requirements for external native global bindings.
template<class StorageMatches>
unsigned nativeGlobalDeclaration(llvm::GlobalVariable &global,
    ebpfos::ImageTypes &types,
    const llvm::SmallPtrSetImpl<const btf_type *> &allocated,
    StorageMatches storageMatches,
    llvm::SmallVectorImpl<llvm::DIGlobalVariableExpression *> &descriptions) {
  if(!global.isDeclaration() || global.use_empty() ||
      global.getAddressSpace() || global.isThreadLocal() ||
      !global.hasExternalLinkage() || global.getSection()==".ksyms" ||
      global.getSection().contains("percpu"))return 0;
  auto ids=types.image.find(BTF_KIND_VAR,global.getName());
  if(ids.size()!=1)return 0;
  auto *variable=types.image.type(ids[0]);
  if(!allocated.count(variable) || btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED ||
      types.declarationTags.count(ids[0]) ||
      !storageMatches(global.getValueType(),variable->type))return 0;
  ebpfos::sourceGlobalDebug(global,descriptions);
  if(descriptions.empty())return 0;
  for(auto *expression:descriptions)
    if(expression->getExpression()->getNumElements()!=0 ||
        !expression->getVariable()->getType())return 0;
  return ids[0];
}
// Collect fixed-offset scalar, NULL-presence and described record reads.
// Shared by source metadata retention and native read import; an address escape, write,
// other pointer use, atomic read or dynamic index supplies no such interface.
struct GlobalScalarRead {
  uint64_t offset; unsigned bits; bool pointerPresence=false; bool recordValue=false;
};
// The containing allocation's address is not exposed. A loaded record pointer
// is used only for NULL tests, address calculations and ordinary field loads;
// its loaded fields retain their normal call/value checks. No writer, atomic
// access, record-address escape or callable-value import is supplied here.
inline bool recordPointerReadUses(llvm::Value &root) {
  using namespace llvm;
  SmallVector<Value *,8> pending{&root};SmallPtrSet<Value *,16> seen;
  bool read=false;
  while(!pending.empty()) {
    Value *pointer=pending.pop_back_val();if(!seen.insert(pointer).second)continue;
    for(User *user:pointer->users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *compare=dyn_cast<ICmpInst>(user)) {
        if(!compare->isEquality() || !isa<ConstantPointerNull>(
            compare->getOperand(compare->getOperand(0)==pointer ? 1 : 0)))return false;
        continue;
      }
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=pointer || gep->getPointerAddressSpace())return false;
        pending.push_back(gep);continue;
      }
      auto *load=dyn_cast<LoadInst>(user);
      if(!load || load->getPointerOperand()!=pointer || load->isAtomic())return false;
      auto *type=load->getType();
      if(!(type->isPointerTy() && !type->getPointerAddressSpace()) &&
          !type->isIntegerTy(8) && !type->isIntegerTy(16) &&
          !type->isIntegerTy(32) && !type->isIntegerTy(64))return false;
      read=true;
    }
  }
  return read;
}
inline bool globalScalarReadUses(llvm::GlobalVariable &global,
    llvm::SmallVectorImpl<GlobalScalarRead> &reads) {
  using namespace llvm;
  auto &layout=global.getParent()->getDataLayout();
  SmallVector<Value *,8> pending{&global};SmallPtrSet<Value *,16> seen;
  while(!pending.empty()) {
    Value *pointer=pending.pop_back_val();if(!seen.insert(pointer).second)continue;
    for(User *user:pointer->users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GEPOperator>(user)) {
        APInt offset(64,0);
        if(gep->getPointerOperand()!=pointer || gep->getPointerAddressSpace() ||
           !gep->accumulateConstantOffset(layout,offset))return false;
        pending.push_back(cast<Value>(user));continue;
      }
      auto *load=dyn_cast<LoadInst>(user);
      auto *integer=load ? dyn_cast<IntegerType>(load->getType()) : nullptr;
      bool presence=load && load->getType()->isPointerTy() &&
          !load->getType()->getPointerAddressSpace() && layout.getPointerSizeInBits(0)==64 &&
          !layout.isNonIntegralAddressSpace(0);
      if(!load || load->getPointerOperand()!=pointer || load->isAtomic() ||
         (!presence && (!integer || (integer->getBitWidth()!=8 && integer->getBitWidth()!=16 &&
                      integer->getBitWidth()!=32 && integer->getBitWidth()!=64))))return false;
      bool recordValue=false;
      if(presence) {
        bool observed=false;
        for(User *consumer:load->users()) {
          if(isa<DbgInfoIntrinsic>(consumer))continue;
          auto *compare=dyn_cast<ICmpInst>(consumer);
          if(!compare || !compare->isEquality() ||
             !isa<ConstantPointerNull>(compare->getOperand(compare->getOperand(0)==load ? 1 : 0)))
            recordValue=true;
          observed=true;
        }
        if(!observed || (recordValue && !recordPointerReadUses(*load)))return false;
      }
      int64_t offset=0;
      if(GetPointerBaseWithConstantOffset(pointer,offset,layout)!=&global || offset<0)return false;
      reads.push_back({uint64_t(offset),presence ? 64u : integer->getBitWidth(),presence,recordValue});
    }
  }
  return !reads.empty();
}
inline bool scalarReadDescription(ebpfos::ImageTypes &types,unsigned id,
    llvm::DIType *source,llvm::ArrayRef<GlobalScalarRead> reads) {
  if(reads.empty())return false;
  for(auto read:reads)
    if(!scalarReadRegion(types,id,source,read.offset,read.bits,read.pointerPresence,read.recordValue))return false;
  return true;
}
// Bind an external source declaration to its actual allocated kernel VAR.
// Scalar/NULL-presence and described record reads are supported. A writer or dynamic
// index or mismatching source layout leaves the original declaration intact.
template<class StorageMatches>
unsigned importGlobalScalarReads(llvm::Module &module, ebpfos::ImageTypes &types,
                                 StorageMatches storageMatches) {
  using namespace llvm;
  unsigned count=0;auto allocated=persistentGlobalVariables(types);
  for(GlobalVariable &global:module.globals()) {
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    unsigned id=nativeGlobalDeclaration(global,types,allocated,storageMatches,descriptions);
    if(!id)continue;
    auto *variable=types.image.type(id);
    SmallVector<GlobalScalarRead,8> reads;
    if(!globalScalarReadUses(global,reads))continue;
    bool complete=true;
    for(auto *expression:descriptions)
      complete &= scalarReadDescription(types,variable->type,
          expression->getVariable()->getType(),reads);
    if(!complete)continue;
    // The stock loader resolves VAR/type and the verifier resolves the real
    // symbol/address space. Do not invent storage, constness or write rights.
    global.setSection(".ksyms");global.setDSOLocal(false);
    global.setVisibility(GlobalValue::DefaultVisibility);++count;
  }
  return count;
}
} // namespace ebpfos::native_set
