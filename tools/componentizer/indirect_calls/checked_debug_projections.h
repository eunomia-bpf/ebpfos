// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// A retained C field declaration describes the expected callback signature
// even when unrelated fields prevent matching the enclosing record to BTF.
// These projections supply only checked-call types, never memory capabilities.
struct CheckedDebugPointers {
  Analysis &source;
  SmallPtrSet<Value *,32> activeValues;
  std::map<DIType *,std::set<unsigned>> nativeShapes;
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
  DIDerivedType *addressOf(DIType *type) {
    return DIDerivedType::get(source.m.getContext(),dwarf::DW_TAG_pointer_type,
      "",nullptr,0,nullptr,type,source.m.getDataLayout().getPointerSizeInBits(0),
      0,0,std::nullopt,DINode::FlagZero);
  }
  bool samePointer(DIType *left,DIType *right) {
    auto *a=pointer(left),*b=pointer(right);if(!a || !b)return false;
    if(a==b)return true;
    if(!source.sourceTypes)source.sourceTypes=std::make_unique<ImageTypes>(source.btfPath.c_str(),source.m.getDataLayout());
    auto &types=*source.sourceTypes;
    auto shapes=[&](DIType *type)->const std::set<unsigned> & {
      auto found=nativeShapes.find(type);if(found!=nativeShapes.end())return found->second;
      std::set<unsigned> ids;
      for(unsigned id:types.pointers) {
        std::set<std::pair<unsigned,DIType *>> seen;
        if(types.describes(id,type,seen,true,true))ids.insert(id);
      }
      return nativeShapes.emplace(type,std::move(ids)).first->second;
    };
    auto &x=shapes(a),&y=shapes(b);if(x.empty() || y.empty())return false;
    // A partial description must not select one of several incompatible
    // native graphs. Keep all qualifiers/tags and require one shared graph.
    unsigned first=*x.begin();
    for(auto *ids:{&x,&y})for(unsigned id:*ids) {
      std::set<std::pair<unsigned,unsigned>> seen;
      if(!types.image.sameGraph(first,id,seen))return false;
    }
    return true;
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
                         bool whole=true,bool loads=true,bool flow=true) {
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
    // Re-entering a loop contributes only an independent declaration at
    // that edge. A cyclic SSA equation alone supplies no type.
    if(!activeValues.insert(value).second)return result;
    auto leave=make_scope_exit([&]{activeValues.erase(value);});
    if(loads && flow) {
      if(auto *target=dyn_cast<Function>(value))
        if(auto *description=target->getSubprogram();description && description->getType())
          result.insert(addressOf(description->getType()));
      SmallVector<std::pair<Value *,Instruction *>,4> incoming;
      if(auto *phi=dyn_cast<PHINode>(value))
        for(unsigned i=0;i<phi->getNumIncomingValues();++i)
          incoming.push_back({phi->getIncomingValue(i),phi->getIncomingBlock(i)->getTerminator()});
      if(auto *select=dyn_cast<SelectInst>(value)) {
        incoming.push_back({select->getTrueValue(),select});
        incoming.push_back({select->getFalseValue(),select});
      }
      std::set<DIType *> shared;bool complete=!incoming.empty(),first=true;
      for(auto &[input,edge]:incoming) {
        auto types=get(input,edge,depth+1,true,true,flow);if(types.empty()){complete=false;break;}
        if(first){shared=std::move(types);first=false;continue;}
        std::set<DIType *> common;
        for(auto *left:shared)for(auto *right:types)if(samePointer(left,right))common.insert(left);
        shared=std::move(common);if(shared.empty()){complete=false;break;}
      }
      if(complete)result.insert(shared.begin(),shared.end());
      // An address of a declared field carries pointer-to-field type. This
      // lets a later load retain the type across selected/merged addresses;
      // it provides no storage extent or access permission to the verifier.
      if(isa<GEPOperator>(value) && valueBase!=value) {
        auto project=[&](DIType *type,int64_t viewAt) {
          auto *p=pointer(type);int64_t relative=0;
          if(!p || __builtin_sub_overflow(valueAt,viewAt,&relative) || relative<0 || uint64_t(relative)>UINT64_MAX/8)return;
          std::set<DIType *> cells;fields(p->getBaseType(),uint64_t(relative)*8,cells);
          for(auto *cell:cells)result.insert(addressOf(cell));
        };
        active(valueBase,use,project);
        for(auto *type:get(valueBase,use,depth+1,true,true,flow))project(type,0);
      }
    }
    if(auto *load=dyn_cast<LoadInst>(value);load && loads) {
      int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,source.m.getDataLayout());
      auto project=[&](DIType *type,int64_t viewAt) {
        auto *p=pointer(type);int64_t relative=0;
        if(!p || __builtin_sub_overflow(offset,viewAt,&relative) || relative<0 || uint64_t(relative)>UINT64_MAX/8)return;
        fields(p->getBaseType(),uint64_t(relative)*8,result);
      };
      active(base,load,project);
      for(auto *type:get(base,load,depth+1,true,true,flow))project(type,0);
    }
    return result;
  }
};
