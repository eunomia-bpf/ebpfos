// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "readonly_argument_contracts.h"
#include "../btf/btf_object_layout.h"

namespace ebpfos::readonly_arguments {
// A read of the incoming object does not require writable byte memory. Keep
// its exact source record so the ordinary BTF verifier, including pointer
// fields and their lifetimes, checks every access. Nothing grants trusted
// provenance, nonnull, an object extent, or permission to write a loaded field.
inline bool recordReadUses(Argument &argument) {
  SmallVector<Value *,16> pending{&argument};SmallPtrSet<Value *,32> seen;
  bool read=false;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(Use &use:value->uses()) {
      auto *user=use.getUser();
      if(isa<DbgVariableIntrinsic>(user) || isa<ICmpInst>(user))continue;
      if(auto *load=dyn_cast<LoadInst>(user)) {
        if(load->getPointerOperand()!=value || load->isAtomic())return false;
        read=true;continue;
      }
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=value)return false;
        pending.push_back(gep);continue;
      }
      if(isa<BitCastInst>(user) || isa<PHINode>(user) || isa<SelectInst>(user)) {
        if(!cast<Instruction>(user)->getType()->isPointerTy())return false;
        pending.push_back(cast<Instruction>(user));continue;
      }
      auto *call=dyn_cast<CallInst>(user);
      if(!call || !call->isArgOperand(&use) || call->hasOperandBundles() ||
          call->isMustTailCall())return false;
      unsigned index=call->getArgOperandNo(&use);
      if(call->paramHasAttr(index,Attribute::ByVal) ||
          call->paramHasAttr(index,Attribute::StructRet) ||
          call->paramHasAttr(index,Attribute::InAlloca) ||
          call->paramHasAttr(index,Attribute::Preallocated))return false;
      // NoCapture alone permits writes. A declaration must promise both
      // effects and capture; a definition is checked through its actual uses.
      if(call->paramHasAttr(index,Attribute::NoCapture) &&
          (call->paramHasAttr(index,Attribute::ReadOnly) ||
           call->paramHasAttr(index,Attribute::ReadNone) || call->onlyReadsMemory())) {
        read|=!call->paramHasAttr(index,Attribute::ReadNone) && !call->doesNotAccessMemory();
        continue;
      }
      auto *callee=call->getCalledFunction();
      if(!callee || callee->isDeclaration() || callee->isInterposable() ||
          index>=callee->arg_size() || call->getFunctionType()!=callee->getFunctionType())return false;
      auto *formal=callee->getArg(index);
      if(formal->hasByValAttr() || formal->hasStructRetAttr() ||
          formal->hasInAllocaAttr() || formal->hasPreallocatedAttr())return false;
      pending.push_back(formal);
    }
  }
  return read;
}

inline bool recordReadContract(Argument &argument,ImageTypes &types) {
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
      argument.hasPreallocatedAttr())return false;
  auto strip=[](DIType *type) {
    SmallPtrSet<DIType *,8> seen;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!seen.insert(type).second || !derived->getAnnotations().empty())return static_cast<DIType *>(nullptr);
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(scalarArgumentSource(argument)));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() || pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=types.layout.getPointerSizeInBits(0))return false;
  auto *record=dyn_cast_or_null<DICompositeType>(strip(pointer->getBaseType()));
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
      record->getName().empty() || !record->getAnnotations().empty())return false;
  // Match the object itself, not a native function spelling: linked private
  // helpers retain source layouts even when their names acquire suffixes.
  auto ids=types.image.find(BTF_KIND_STRUCT,record->getName());
  return ids.size()==1 && objectParameterLayout(types,ids.front(),record) &&
      recordReadUses(argument);
}
inline unsigned retainRecordReadContracts(Module &module,ImageTypes &types) {
  return retainReadContracts(module,[&](Argument &argument) {return recordReadContract(argument,types);});
}
} // namespace ebpfos::readonly_arguments
