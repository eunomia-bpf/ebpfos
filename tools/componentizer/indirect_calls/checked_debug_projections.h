// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// A retained C field declaration describes the expected callback signature
// even when unrelated fields prevent matching the enclosing record to BTF.
// These projections supply only checked-call types, never memory capabilities.
struct CheckedDebugPointers {
  Analysis &source;
  struct Declaration {DbgValueInst *debug;int64_t offset;};
  std::map<Value *,SmallVector<Declaration,2>> declarations;
  explicit CheckedDebugPointers(Analysis &source):source(source) {
    for(auto &f:source.m)for(auto &i:instructions(f))if(auto *debug=dyn_cast<DbgValueInst>(&i)) {
      Value *base=nullptr;int64_t offset=0;
      if(location(debug,base,offset))declarations[base].push_back({debug,offset});
    }
  }
  bool location(DbgValueInst *debug,Value *&base,int64_t &offset) {
    if(debug->getNumVariableLocationOps()!=1 || debug->isKillLocation())return false;
    auto *value=debug->getValue();
    if(!value || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return false;
    SmallVector<uint64_t,8> operations(debug->getExpression()->getElements());
    if(!operations.empty() && operations.back()==dwarf::DW_OP_stack_value)operations.pop_back();
    auto *expression=DIExpression::get(source.m.getContext(),operations);int64_t adjustment=0;
    if(!expression->isValid() || !expression->extractIfOffset(adjustment))return false;
    base=GetPointerBaseWithConstantOffset(value,offset,source.m.getDataLayout());
    return !__builtin_add_overflow(offset,adjustment,&offset);
  }
  static DIType *unqualified(DIType *type) {
    SmallPtrSet<DIType *,8> seen;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
         tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      if(!seen.insert(type).second)return nullptr;
      type=derived->getBaseType();
    }
    return type;
  }
  DIDerivedType *pointer(DIType *type) {
    auto *p=dyn_cast_or_null<DIDerivedType>(unqualified(type));
    return p && p->getTag()==dwarf::DW_TAG_pointer_type &&
      p->getSizeInBits()==source.m.getDataLayout().getPointerSizeInBits(0) ? p : nullptr;
  }
  void fields(DIType *type,uint64_t at,std::set<DIType *> &result,unsigned depth=0) {
    if(depth>16)return;
    auto *plain=unqualified(type);if(!plain)return;
    uint64_t width=source.m.getDataLayout().getPointerSizeInBits(0),size=plain->getSizeInBits();
    if(at>size || width>size-at)return;
    if(pointer(plain)) {if(!at && size==width)result.insert(type);return;}
    auto *record=dyn_cast<DICompositeType>(plain);
    if(!record || record->isForwardDecl())return;
    unsigned tag=record->getTag();
    if(tag==dwarf::DW_TAG_structure_type || tag==dwarf::DW_TAG_union_type) {
      for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element)) {
        if(member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() || member->isBitField())continue;
        uint64_t start=member->getOffsetInBits(),span=member->getSizeInBits();
        if(start>size || span>size-start || at<start || at-start>span || width>span-(at-start))continue;
        fields(member->getBaseType(),at-start,result,depth+1);
      }
    } else if(tag==dwarf::DW_TAG_array_type) {
      auto *element=record->getBaseType();uint64_t stride=element ? element->getSizeInBits() : 0;
      if(!stride || record->getElements().size()!=1)return;
      auto *range=dyn_cast_or_null<DISubrange>(record->getElements()[0]);
      auto *count=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
      if(!count || !count->getValue().isIntN(64) || count->isNegative() ||
         !count->getZExtValue() || count->getZExtValue()>UINT64_MAX/stride ||
         count->getZExtValue()*stride!=size || at/stride>=count->getZExtValue())return;
      fields(element,at%stride,result,depth+1);
    }
  }
  std::set<DIType *> get(Value *value,Instruction *use,unsigned depth=0,
                         bool whole=true,bool loads=true) {
    std::set<DIType *> result;
    if(depth>16 || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return result;
    value=value->stripPointerCastsAndAliases();
    int64_t valueAt=0;auto *valueBase=GetPointerBaseWithConstantOffset(value,valueAt,source.m.getDataLayout());
    auto active=[&](Value *base,Instruction *where,auto consume) {
      auto found=declarations.find(base);if(found==declarations.end())return;
      for(auto &declaration:found->second) {
        Value *current=nullptr;int64_t at=0;
        if(!location(declaration.debug,current,at) || current!=base || at!=declaration.offset)continue;
        Analysis::SourceView view{base,at,0,{declaration.debug}};
        if(source.viewApplies(view,where))consume(declaration.debug->getVariable()->getType(),at);
      }
    };
    if(whole)active(valueBase,use,[&](DIType *type,int64_t at) {if(at==valueAt && pointer(type))result.insert(type);});
    if(auto *load=dyn_cast<LoadInst>(value);load && loads) {
      int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,source.m.getDataLayout());
      auto project=[&](DIType *type,int64_t viewAt) {
        auto *p=pointer(type);int64_t relative=0;
        if(!p || __builtin_sub_overflow(offset,viewAt,&relative) || relative<0 || uint64_t(relative)>UINT64_MAX/8)return;
        fields(p->getBaseType(),uint64_t(relative)*8,result);
      };
      active(base,load,project);
      for(auto *type:get(base,load,depth+1))project(type,0);
    }
    return result;
  }
};
