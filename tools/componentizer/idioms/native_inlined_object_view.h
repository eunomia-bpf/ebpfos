// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/InstIterator.h>

namespace ebpfos {
// An opaque source declaration carries no fields. An inlined C parameter can
// retain the complete source definition used by this body. Recover that
// description only, with no instruction, pointer or argument-contract change.
inline llvm::DIType *nativeInlinedObjectView(ImageTypes &types,unsigned id,
                                            const llvm::Value &input) {
  using namespace llvm;
  auto *argument=dyn_cast<Argument>(&input);
  auto *native=types.image.type(types.image.strip(id));
  if(!argument || !input.getType()->isPointerTy() || input.getType()->getPointerAddressSpace() ||
      !native || !btf_is_ptr(native))return nullptr;
  unsigned object=types.image.strip(native->type);
  auto *record=types.image.type(object);
  auto name=types.image.name(object);
  if(!record || !btf_is_struct(record) || !record->size || name.empty())return nullptr;
  auto *function=argument->getParent();auto *scope=function->getSubprogram();
  if(!scope)return nullptr;
  DIType *view=nullptr;bool conflict=false;
  auto observe=[&](DILocalVariable *variable,DIExpression *expression,
                   Value *value,DILocation *location) {
    if(value!=&input || !variable->getArg() || expression->getNumElements())return;
    auto *callee=variable->getScope()->getSubprogram();
    if(!callee || callee==scope || !location || !location->getInlinedAt())return;
    auto *outer=location;
    while(outer->getInlinedAt())outer=outer->getInlinedAt();
    auto signature=callee->getType() ? callee->getType()->getTypeArray():DITypeRefArray();
    auto *type=variable->getType();
    if(location->getScope()->getSubprogram()!=callee || outer->getScope()->getSubprogram()!=scope ||
        variable->getArg()>=signature.size() || signature[variable->getArg()]!=type ||
        !variable->getAnnotations().empty() || !callee->getAnnotations().empty() ||
        !objectParameterLayout(types,id,type)) {conflict=true;return;}
    while(auto *alias=dyn_cast<DIDerivedType>(type)) {
      if(alias->getTag()!=dwarf::DW_TAG_typedef)break;
      type=alias->getBaseType();
    }
    auto *pointer=dyn_cast<DIDerivedType>(type);
    if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getSizeInBits()!=64 || pointer->getDWARFAddressSpace() ||
        !pointer->getAnnotations().empty()) {conflict=true;return;}
    view=pointer->getBaseType();
  };
  for(const Instruction &instruction:instructions(function)) {
    if(auto *debug=dyn_cast<DbgValueInst>(&instruction);debug && debug->getNumVariableLocationOps()==1)
      observe(debug->getVariable(),debug->getExpression(),debug->getValue(),debug->getDebugLoc());
    for(const DPValue &debug:instruction.getDbgValueRange())
      if(debug.getType()==DPValue::LocationType::Value && debug.getNumVariableLocationOps()==1)
        observe(debug.getVariable(),debug.getExpression(),debug.getVariableLocationOp(0),debug.getDebugLoc());
  }
  if(conflict || !view)return nullptr;
  // Anchor each whole-object GEP to the actual source struct and field index.
  // A same-size alternate record or reordered physical field cannot borrow
  // the inlined parameter's debug description. The caller separately checks
  // every resulting load/store and rejects escapes, calls and pointer loads.
  SmallVector<const Value *,8> pending{&input};SmallPtrSet<const Value *,16> seen;
  bool accessed=false;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(const Use &use:value->uses()) {
      auto *user=use.getUser();
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        auto *storage=dyn_cast<StructType>(gep->getSourceElementType());
        auto *zero=gep->getNumIndices()==2 ? dyn_cast<ConstantInt>(gep->getOperand(1)):nullptr;
        auto *index=zero ? dyn_cast<ConstantInt>(gep->getOperand(2)):nullptr;
        if(gep->getPointerOperand()!=value || !storage || storage->isOpaque() ||
            !storage->hasName() || storage->getName()!="struct."+name || !zero || !zero->isZero() ||
            !index || index->getValue().getActiveBits()>32 || index->getZExtValue()>=btf_vlen(record) ||
            storage->getNumElements()!=btf_vlen(record) ||
            storage->containsScalableVectorType() || !storage->isSized())return nullptr;
        unsigned field=index->getZExtValue();auto member=btf_members(record)[field];
        auto *scalar=types.image.type(types.image.strip(member.type));
        auto *layout=types.layout.getStructLayout(storage);
        if(!scalar || (!btf_is_int(scalar) && !btf_is_enum(scalar) && !btf_is_enum64(scalar)) ||
            btf_member_bitfield_size(record,field) || layout->getSizeInBytes()!=record->size ||
            layout->getElementOffsetInBits(field)!=btf_member_bit_offset(record,field) ||
            !storage->getElementType(field)->isIntegerTy(scalar->size*8))return nullptr;
        accessed=true;continue;
      }
      if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality())continue;
      if((isa<BitCastInst>(user) || isa<FreezeInst>(user)) && user->getType()->isPointerTy() &&
          !user->getType()->getPointerAddressSpace()) {pending.push_back(user);continue;}
      return nullptr;
    }
  }
  return accessed ? view:nullptr;
}
}
