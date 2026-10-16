// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// A retained C field declaration describes the expected callback signature
// even when unrelated fields prevent matching the enclosing record to BTF.
// These projections supply only checked-call types, never memory capabilities.
struct CheckedDebugPointers {
  Analysis &source;
  SmallPtrSet<Value *,32> activeValues;
  SmallPtrSet<Value *,32> activeAffine;
  std::map<DIType *,std::set<unsigned>> nativeShapes;
  struct Declaration {DbgValueInst *debug;int64_t offset;};
  std::map<Value *,SmallVector<Declaration,2>> declarations;
  std::map<Value *,SmallVector<DbgDeclareInst *,2>> storageDeclarations;
  explicit CheckedDebugPointers(Analysis &source):source(source) {
    for(auto &f:source.m)for(auto &i:instructions(f)) {
      if(auto *debug=dyn_cast<DbgValueInst>(&i)) {
        Value *base=nullptr;int64_t offset=0;
        if(location(debug,base,offset))declarations[base].push_back({debug,offset});
      }
      if(auto *debug=dyn_cast<DbgDeclareInst>(&i);debug && debug->getNumVariableLocationOps()==1 &&
         !debug->isKillLocation() && !debug->getExpression()->getNumElements())
        if(auto *address=debug->getAddress();address && address->getType()->isPointerTy() &&
           !address->getType()->getPointerAddressSpace())storageDeclarations[address].push_back(debug);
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
  // A pointer-sized C union can explicitly declare several callback types
  // for the same cell. Keep that witness separate from conflicting views of
  // an SSA value or unrelated records with the same physical representation.
  bool callbackUnion(DIType *type,uint64_t at,std::set<DIType *> &result,unsigned depth=0) {
    auto *plain=unqualified(type);if(!plain || depth>16)return false;
    auto *record=dyn_cast<DICompositeType>(plain);
    uint64_t width=source.m.getDataLayout().getPointerSizeInBits(0),size=plain->getSizeInBits();
    if(!record || record->isForwardDecl() || at>size || width>size-at)return false;
    if(record->getTag()==dwarf::DW_TAG_union_type && !at && size==width) {
      std::set<DIType *> members;
      for(auto *element:record->getElements()) {
        auto *member=dyn_cast<DIDerivedType>(element);
        auto *p=member ? pointer(member->getBaseType()) : nullptr;
        if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
           member->isBitField() || member->getOffsetInBits() || member->getSizeInBits()!=width ||
           !p || !isa_and_nonnull<DISubroutineType>(unqualified(p->getBaseType())))return false;
        members.insert(member->getBaseType());
      }
      if(members.size()<2)return false;
      result.insert(members.begin(),members.end());return true;
    }
    if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
    bool found=false;
    for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element)) {
      if(member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() || member->isBitField())continue;
      uint64_t start=member->getOffsetInBits(),span=member->getSizeInBits();
      if(start>size || span>size-start || at<start || at-start>span || width>span-(at-start))continue;
      found |= callbackUnion(member->getBaseType(),at-start,result,depth+1);
    }
    return found;
  }
  std::set<DIType *> unionSignatures(Value *value,Instruction *use) {
    std::set<DIType *> result;
    auto *load=dyn_cast<LoadInst>(value->stripPointerCastsAndAliases());
    if(!load || load->isAtomic() || load->getPointerAddressSpace())return result;
    int64_t at=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),at,source.m.getDataLayout());
    if(at<0 || uint64_t(at)>UINT64_MAX/8)return result;
    for(auto *view:get(base,load)) {
      auto *p=pointer(view);if(!p)continue;
      std::set<DIType *> cells;fields(p->getBaseType(),uint64_t(at)*8,cells);
      if(cells.empty())continue;
      std::set<DIType *> members;
      if(!callbackUnion(p->getBaseType(),uint64_t(at)*8,members))return {};
      if(!result.empty() && result!=members)return {};
      result=std::move(members);
    }
    return result;
  }
  // Retain every overlapping source subobject; the caller must still
  // reconcile full callback graphs. This proves a type, never an extent.
  void subobjects(DIType *type,uint64_t at,uint64_t bits,
                  std::set<DIType *> &result,unsigned depth=0) {
    if(depth>16 || !bits)return;
    auto *plain=unqualified(type);if(!plain)return;
    uint64_t size=plain->getSizeInBits();
    if(at>size || bits>size-at)return;
    if(!at && bits==size){result.insert(type);return;}
    auto *record=dyn_cast<DICompositeType>(plain);
    if(!record || record->isForwardDecl())return;
    if(record->getTag()==dwarf::DW_TAG_structure_type || record->getTag()==dwarf::DW_TAG_union_type) {
      for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element)) {
        if(member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() || member->isBitField())continue;
        uint64_t start=member->getOffsetInBits(),span=member->getSizeInBits();
        if(start>size || span>size-start || at<start || at-start>span || bits>span-(at-start))continue;
        subobjects(member->getBaseType(),at-start,bits,result,depth+1);
      }
    } else if(record->getTag()==dwarf::DW_TAG_array_type) {
      auto *element=unqualified(record->getBaseType());uint64_t stride=element ? element->getSizeInBits() : 0;
      if(stride && size%stride==0)subobjects(record->getBaseType(),at%stride,bits,result,depth+1);
    }
  }
  // Validate the complete declared array, including dimensions outside the
  // current projection. A matching byte count alone cannot establish a row.
  bool arrayDimension(DICompositeType *description,unsigned dimension,
                      uint64_t &count,uint64_t &inner) {
    if(!description || description->isForwardDecl() ||
       description->getTag()!=dwarf::DW_TAG_array_type ||
       dimension>=description->getElements().size())return false;
    auto *element=unqualified(description->getBaseType());
    uint64_t total=element ? element->getSizeInBits() : 0;
    if(!total)return false;
    for(unsigned d=description->getElements().size();d-- >0;) {
      auto *range=dyn_cast_or_null<DISubrange>(description->getElements()[d]);
      auto *extent=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
      auto *lower=range ? range->getLowerBound().dyn_cast<ConstantInt *>() : nullptr;
      if(!extent || extent->isNegative() || extent->getValue().getActiveBits()>64 ||
         (range->getRawLowerBound() && (!lower || !lower->isZero())) ||
         range->getRawUpperBound() || range->getRawStride() ||
         !extent->getZExtValue() || total>UINT64_MAX/extent->getZExtValue())return false;
      if(d==dimension){inner=total;count=extent->getZExtValue();}
      total*=extent->getZExtValue();
    }
    return total==description->getSizeInBits();
  }
  std::set<DIType *> indexed(GEPOperator *gep,DIType *type) {
    std::set<DIType *> result;auto *p=pointer(type);if(!p)return result;
    auto &layout=source.m.getDataLayout();auto *physical=gep->getSourceElementType();
    auto size=[&](Type *type)->uint64_t {
      if(!type->isSized())return 0;
      auto bits=layout.getTypeAllocSizeInBits(type);return bits.isScalable() ? 0 : bits.getFixedValue();
    };
    auto *plain=unqualified(p->getBaseType());
    // The leading index advances complete objects of the declared type.
    // Bounds and dereferenceability of its actual value remain obligations
    // of the unchanged source load, not of this signature projection.
    if(!plain || !size(physical))return result;
    using Cell=std::pair<DIType *,unsigned>;
    std::set<Cell> cells;
    if(plain->getSizeInBits()==size(physical))cells.insert({p->getBaseType(),0});
    else {
      // Array decay can index a declared array using its element/row as the
      // GEP source type. Consume precisely its first dimension, then keep
      // every remaining dimension for the ordinary indexed projection.
      auto *description=dyn_cast<DICompositeType>(plain);
      uint64_t count=0,inner=0;
      if(arrayDimension(description,0,count,inner) && inner==size(physical)) {
        auto *constant=dyn_cast<ConstantInt>(*gep->idx_begin());
        if(constant && (constant->isNegative() || constant->getValue().getActiveBits()>64 ||
                       constant->getZExtValue()>=count))return result;
        if(description->getElements().size()==1)cells.insert({description->getBaseType(),0});
        else cells.insert({description,1});
      }
      // An array GEP can start at a record's first array member without an
      // intervening zero-offset GEP. Only a zero leading index keeps that
      // source subobject; another index would use the wrong record stride.
      auto *leading=dyn_cast<ConstantInt>(*gep->idx_begin());
      if(cells.empty()) {
        auto *record=dyn_cast<DICompositeType>(plain);
        if(!record || (record->getTag()!=dwarf::DW_TAG_structure_type &&
                       record->getTag()!=dwarf::DW_TAG_union_type) ||
           !leading || !leading->isZero())return result;
        std::set<DIType *> fields;subobjects(p->getBaseType(),0,size(physical),fields);
        for(auto *field:fields)cells.insert({field,0});
      }
    }
    bool first=true;
    for(auto &index:gep->indices()) {
      if(first){first=false;continue;}
      std::set<Cell> next;
      if(auto *record=dyn_cast<StructType>(physical)) {
        auto *constant=dyn_cast<ConstantInt>(index);if(!constant || constant->getValue().getActiveBits()>32)return result;
        unsigned field=constant->getZExtValue();if(field>=record->getNumElements())return result;
        auto *element=record->getElementType(field);uint64_t width=size(element);
        for(auto [cell,dimension]:cells)if(!dimension) {
          std::set<DIType *> fields;
          subobjects(cell,layout.getStructLayout(record)->getElementOffsetInBits(field),width,fields);
          for(auto *field:fields)next.insert({field,0});
        }
        physical=element;
      } else if(auto *array=dyn_cast<ArrayType>(physical)) {
        auto *element=array->getElementType();uint64_t stride=size(element);
        if(!stride || !array->getNumElements())return result;
        auto *constant=dyn_cast<ConstantInt>(index);
        if(constant && (constant->isNegative() || constant->getValue().getActiveBits()>64 || constant->getZExtValue()>=array->getNumElements()))return result;
        for(auto [cell,dimension]:cells) {
          auto *description=dyn_cast_or_null<DICompositeType>(unqualified(cell));
          if(!description || description->getTag()!=dwarf::DW_TAG_array_type ||
             dimension>=description->getElements().size())continue;
          uint64_t inner=0,count=0;
          if(!arrayDimension(description,dimension,count,inner) ||
             count!=array->getNumElements() || inner!=stride)continue;
          if(dimension+1==description->getElements().size())next.insert({description->getBaseType(),0});
          else next.insert({description,dimension+1});
        }
        physical=element;
      } else return result;
      cells=std::move(next);if(cells.empty())return result;
    }
    for(auto [cell,dimension]:cells)if(!dimension)result.insert(addressOf(cell));
    return result;
  }
  // A container declaration can describe an address before/after the SSA
  // value (list nodes commonly point into their container). Preserve that
  // signed displacement across joins only when every edge has the same
  // complete pointer graph and displacement. Cycles add no independent fact.
  std::set<std::pair<DIType *,int64_t>> affine(Value *value,Instruction *use,unsigned depth=0) {
    std::set<std::pair<DIType *,int64_t>> result;
    if(depth>16 || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return result;
    value=value->stripPointerCastsAndAliases();
    int64_t valueAt=0;auto *base=GetPointerBaseWithConstantOffset(value,valueAt,source.m.getDataLayout());
    auto found=declarations.find(base);
    if(found!=declarations.end())for(auto &declaration:found->second) {
      Value *current=nullptr;int64_t at=0,relative=0;
      if(!location(declaration.debug,current,at) || current!=base || at!=declaration.offset ||
         __builtin_sub_overflow(at,valueAt,&relative))continue;
      auto *type=declaration.debug->getVariable()->getType();
      Analysis::SourceView view{base,at,0,{declaration.debug}};
      if(pointer(type) && source.viewApplies(view,use))result.insert({type,relative});
    }
    if(!activeAffine.insert(value).second)return result;
    auto leave=make_scope_exit([&]{activeAffine.erase(value);});
    if(base!=value) {
      for(auto &[type,at]:affine(base,use,depth+1)) {
        int64_t relative=0;
        if(!__builtin_sub_overflow(at,valueAt,&relative))result.insert({type,relative});
      }
      return result;
    }
    SmallVector<std::pair<Value *,Instruction *>,4> incoming;
    if(auto *phi=dyn_cast<PHINode>(value))for(unsigned i=0;i<phi->getNumIncomingValues();++i)
      incoming.push_back({phi->getIncomingValue(i),phi->getIncomingBlock(i)->getTerminator()});
    if(auto *select=dyn_cast<SelectInst>(value)) {
      incoming.push_back({select->getTrueValue(),select});
      incoming.push_back({select->getFalseValue(),select});
    }
    std::set<std::pair<DIType *,int64_t>> shared;bool complete=!incoming.empty(),first=true;
    for(auto &[input,edge]:incoming) {
      auto views=affine(input,edge,depth+1);if(views.empty()){complete=false;break;}
      if(first){shared=std::move(views);first=false;continue;}
      std::set<std::pair<DIType *,int64_t>> common;
      for(auto &[left,at]:shared)for(auto &[right,otherAt]:views)
        if(at==otherAt && samePointer(left,right))common.insert({left,at});
      shared=std::move(common);if(shared.empty()){complete=false;break;}
    }
    if(complete)result.insert(shared.begin(),shared.end());
    return result;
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
      // dbg.declare describes storage, unlike dbg.value's pointer value.
      // A complete by-value formal/local allocation supplies its actual C
      // object type even when LLVM merged its physical record spelling.
      // Keep this solely in signature projections: no receiver capability,
      // bounds, trust or write permission follows from a debug declaration.
      auto storage=storageDeclarations.find(value);
      if(storage!=storageDeclarations.end())for(auto *debug:storage->second) {
        Type *physical=nullptr;
        if(auto *argument=dyn_cast<Argument>(value);argument && argument->getParent()==debug->getFunction())
          physical=argument->getParamByValType();
        if(auto *allocation=dyn_cast<AllocaInst>(value))
          if(auto *count=dyn_cast<ConstantInt>(allocation->getArraySize());count && count->isOne())
            physical=allocation->getAllocatedType();
        auto *type=debug->getVariable()->getType();auto *plain=unqualified(type);
        if(!physical || !physical->isSized() || !plain || debug->getExpression()->getNumElements())continue;
        auto bits=source.m.getDataLayout().getTypeAllocSizeInBits(physical);
        Analysis::SourceView view{value,0,0,{debug}};
        if(!bits.isScalable() && bits.getFixedValue()==plain->getSizeInBits() && source.viewApplies(view,use))
          result.insert(addressOf(type));
      }
      if(auto *global=dyn_cast<GlobalVariable>(value)) {
        SmallVector<DIGlobalVariableExpression *,2> descriptions;global->getDebugInfo(descriptions);
        for(auto *description:descriptions) {
          auto *type=description->getVariable()->getType();auto *plain=unqualified(type);
          if(!plain || !global->getValueType()->isSized())continue;
          auto bits=source.m.getDataLayout().getTypeAllocSizeInBits(global->getValueType());
          if(bits.isScalable())continue;
          auto *expression=description->getExpression();
          if(!expression->getNumElements()) {
            if(bits.getFixedValue()==plain->getSizeInBits())result.insert(addressOf(type));
          } else {
            // SROA can split a source table into separate scalar globals.
            // A lone fragment describes this exact storage slice, not the
            // enclosing record. Retain every complete subobject alternative.
            auto operations=expression->getElements();auto fragment=expression->getFragmentInfo();
            if(operations.size()!=3 || operations[0]!=dwarf::DW_OP_LLVM_fragment ||
               !fragment || !fragment->SizeInBits || fragment->SizeInBits!=bits.getFixedValue())continue;
            std::set<DIType *> cells;
            subobjects(type,fragment->OffsetInBits,fragment->SizeInBits,cells);
            for(auto *cell:cells)result.insert(addressOf(cell));
          }
        }
      }
      if(auto *gep=dyn_cast<GEPOperator>(value);gep && !gep->hasAllConstantIndices())
        for(auto *type:get(gep->getPointerOperand(),use,depth+1,true,true,flow)) {
          auto cells=indexed(gep,type);result.insert(cells.begin(),cells.end());
        }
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
        if(flow)for(auto &[type,at]:affine(valueBase,use,depth+1))project(type,at);
      }
    }
    if(auto *load=dyn_cast<LoadInst>(value);load && loads) {
      int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,source.m.getDataLayout());
      auto project=[&](DIType *type,int64_t viewAt) {
        auto *p=pointer(type);int64_t relative=0;
        if(!p || __builtin_sub_overflow(offset,viewAt,&relative) || relative<0 || uint64_t(relative)>UINT64_MAX/8)return;
        fields(p->getBaseType(),uint64_t(relative)*8,result);
      };
      SmallVector<std::pair<DIType *,int64_t>,8> views;
      active(base,load,[&](DIType *type,int64_t at){views.push_back({type,at});});
      for(auto *type:get(base,load,depth+1,true,true,flow))views.push_back({type,0});
      if(flow)for(auto &[type,at]:affine(base,load,depth+1))views.push_back({type,at});
      // Union slots can hold pointers to different operation tables. A
      // typed aggregate GEP constrains that choice by its actual stride;
      // the spelling of LLVM's possibly merged record is not an identity.
      auto *gep=dyn_cast<GEPOperator>(load->getPointerOperand()->stripPointerCastsAndAliases());
      uint64_t stride=0;
      if(flow && gep && gep->getPointerOperand()->stripPointerCastsAndAliases()==base &&
         (gep->getSourceElementType()->isStructTy() || gep->getSourceElementType()->isArrayTy()) &&
         gep->getSourceElementType()->isSized()) {
        auto bits=source.m.getDataLayout().getTypeAllocSizeInBits(gep->getSourceElementType());
        if(!bits.isScalable())stride=bits.getFixedValue();
      }
      auto matches=[&](DIType *type) {
        auto *p=pointer(type);auto *plain=p ? unqualified(p->getBaseType()) : nullptr;
        return stride && plain && plain->getSizeInBits()==stride;
      };
      bool constrained=llvm::any_of(views,[&](auto &view){return !view.second && matches(view.first);});
      for(auto &[type,at]:views)if(!constrained || at || matches(type))project(type,at);
    }
    return result;
  }
};
