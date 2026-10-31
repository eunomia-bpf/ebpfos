// SPDX-License-Identifier: GPL-2.0-only
// Internal helpers for the LLVM matching-image BTF analysis.
#ifndef EBPFOS_BTF_STORAGE_TYPES_H
#define EBPFOS_BTF_STORAGE_TYPES_H
// Check only a physical union's byte tail. Pointer fields before the tail
// remain represented by the selected native alternative; no alternative
// may hide a pointer in the byte array. This describes layout, not write
// authority, pointer provenance or a value's active union alternative.
static bool scalarStorageTail(const ebpfos::BTF &image,unsigned id,uint64_t start,
                              std::set<unsigned> &active) {
  id=image.strip(id);auto *type=image.type(id);
  int64_t bytes=id?btf__resolve_size(image.data,id):-1;
  if(!type || bytes<0 || start>uint64_t(bytes))return false;
  if(start==uint64_t(bytes))return true;
  if(!active.insert(id).second)return false;
  bool result=false;
  if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))result=true;
  else if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t element=btf__resolve_size(image.data,array->type);
    if(element>0 && array->nelems && uint64_t(element)<=UINT64_MAX/array->nelems &&
        uint64_t(element)*array->nelems==uint64_t(bytes)) {
      uint64_t first=start/element;
      result=scalarStorageTail(image,array->type,start%element,active) &&
          (first+1==array->nelems || image.scalarStorage(array->type,active));
    }
  } else if(btf_is_struct(type) || btf_is_union(type)) {
    result=btf_vlen(type)!=0;
    for(unsigned i=0;i<btf_vlen(type) && result;++i) {
      auto member=btf_members(type)[i];uint64_t bit=btf_member_bit_offset(type,i);
      unsigned width=btf_member_bitfield_size(type,i);
      auto *leaf=image.type(image.strip(member.type));
      int64_t extent=btf__resolve_size(image.data,member.type);
      if(width) {
        result=leaf && (btf_is_int(leaf) || btf_is_enum(leaf) || btf_is_enum64(leaf)) &&
            width<=uint64_t(leaf->size)*8 && bit<=uint64_t(bytes)*8 &&
            width<=uint64_t(bytes)*8-bit;
        continue;
      }
      if(bit%8 || extent<0 || bit/8>uint64_t(bytes) ||
          uint64_t(extent)>uint64_t(bytes)-bit/8) {result=false;break;}
      uint64_t offset=bit/8;
      if(offset+uint64_t(extent)<=start)continue;
      result=scalarStorageTail(image,member.type,start>offset?start-offset:0,active);
    }
  }
  active.erase(id);return result;
}
static bool matches(ImageTypes &types, Type *value, unsigned id) {
  if (!id) return value->isVoidTy();
  auto *type=types.image.type(types.image.strip(id));
  if (!type) return false;
  if (btf_is_ptr(type)) return value->isPointerTy() && value->getPointerAddressSpace()==0;
  if (!btf_is_int(type) && !btf_is_enum(type) && !btf_is_enum64(type)) return false;
  return value->isIntegerTy(type->size*8) ||
      (btf_is_int(type) && btf_int_encoding(type)&BTF_INT_BOOL && value->isIntegerTy(1));
}
// Source VARs describe allocated storage, not a function's register ABI.
// Check every physical field and array bound; LLVM may include explicit byte
// padding and merge identified records with identical physical layouts.
static bool matchesStorage(ImageTypes &types, Type *value, unsigned id) {
  if (auto *record=dyn_cast<StructType>(value))
    if (record->containsScalableVectorType())return false;
  if (!value->isIntegerTy() && !value->isPointerTy() && !value->isArrayTy() && !value->isStructTy())return false;
  auto *native=types.image.type(types.image.strip(id));
  int64_t bytes=btf__resolve_size(types.image.data,id);
  if (!native || !value->isSized() || bytes<0 ||
      types.layout.getTypeAllocSize(value).isScalable() ||
      types.layout.getTypeAllocSize(value).getFixedValue()!=uint64_t(bytes))return false;
  if (btf_is_int(native) || btf_is_enum(native) || btf_is_enum64(native) || btf_is_ptr(native))
    return matches(types,value,id);
  if (btf_is_array(native)) {
    auto *array=dyn_cast<ArrayType>(value);auto *bound=btf_array(native);
    if (array && array->getNumElements()==bound->nelems &&
        matchesStorage(types,array->getElementType(),bound->type))return true;
    // BTF flattens C array dimensions. LLVM retains their nesting. Only
    // normalize nonempty array layers; all leaf storage remains checked.
    Type *physical=value;unsigned element=id;uint64_t physicalCount=1,nativeCount=1;
    while (auto *layer=dyn_cast<ArrayType>(physical)) {
      if (!layer->getNumElements() ||
          __builtin_mul_overflow(physicalCount,layer->getNumElements(),&physicalCount))return false;
      physical=layer->getElementType();
    }
    for (unsigned depth=0;;++depth) {
      auto *layer=types.image.type(types.image.strip(element));
      if (!layer)return false;
      if (!btf_is_array(layer))break;
      auto *shape=btf_array(layer);
      if (depth>=64 || !shape->nelems ||
          __builtin_mul_overflow(nativeCount,uint64_t(shape->nelems),&nativeCount))return false;
      element=shape->type;
    }
    if (physicalCount==nativeCount && matchesStorage(types,physical,element))return true;
    auto elementBytes=btf__resolve_size(types.image.data,element);
    return elementBytes>0 && ebpfos::arrayStorageSegments(value,types.layout,elementBytes,
        [&](Type *member){return matchesStorage(types,member,element);});
  }
  auto *record=dyn_cast<StructType>(value);
  if (!record || (!btf_is_struct(native) && !btf_is_union(native)))return false;
  auto *layout=types.layout.getStructLayout(record);
  if (btf_is_union(native)) {
    if (!record->getNumElements() || layout->getElementOffset(0)!=0)return false;
    if (record->getNumElements()!=1) {
      // Keep the exact native extent and one actual alternative at offset
      // zero. Its contiguous byte tail may cover scalar storage or padding
      // in every alternative, never another pointer representation.
      if (record->getNumElements()!=2)return false;
      auto *tail=dyn_cast<ArrayType>(record->getElementType(1));
      auto head=types.layout.getTypeAllocSize(record->getElementType(0));
      if (!tail || !tail->getElementType()->isIntegerTy(8) || head.isScalable() ||
          layout->getElementOffset(1)!=head.getFixedValue() ||
          head.getFixedValue()+tail->getNumElements()!=uint64_t(bytes))return false;
      std::set<unsigned> seen;
      if (!scalarStorageTail(types.image,id,head.getFixedValue(),seen))return false;
    }
    for (unsigned i=0;i<btf_vlen(native);++i)
      if (!btf_member_bitfield_size(native,i) &&
          matchesStorage(types,record->getElementType(0),btf_members(native)[i].type))return true;
    return false;
  }
  SmallVector<bool,16> occupied(record->getNumElements(),false);
  SmallVector<bool,16> bitStorage(record->getNumElements(),false);
  SmallVector<std::pair<uint64_t,uint64_t>,16> spans;
  SmallVector<std::pair<uint64_t,uint64_t>,16> bitSpans;
  for (unsigned i=0;i<btf_vlen(native);++i) {
    uint64_t bit=btf_member_bit_offset(native,i),width=btf_member_bitfield_size(native,i);
    if (width) {
      auto *leaf=types.image.type(types.image.strip(btf_members(native)[i].type));
      if (!leaf || (!btf_is_int(leaf) && !btf_is_enum(leaf) && !btf_is_enum64(leaf)) ||
          width>uint64_t(leaf->size)*8 || bit>uint64_t(bytes)*8 ||
          width>uint64_t(bytes)*8-bit)return false;
      // Clang coalesces adjacent native bitfields into an integer storage
      // element. Check their actual bit intervals, never a pointer/byte
      // array or a same-sized record in place of that element.
      for (auto span:bitSpans)if (bit<span.second && span.first<bit+width)return false;
      bool found=false;
      for (unsigned j=0;j<record->getNumElements();++j) {
        auto *integer=dyn_cast<IntegerType>(record->getElementType(j));
        uint64_t start=layout->getElementOffset(j)*8;
        if (!integer || (occupied[j] && !bitStorage[j]) || bit<start ||
            bit-start>integer->getBitWidth() || width>integer->getBitWidth()-(bit-start))continue;
        occupied[j]=bitStorage[j]=true;found=true;break;
      }
      if (!found)return false;
      bitSpans.push_back({bit,bit+width});
      spans.push_back({bit/8,(bit+width+7)/8});
      continue;
    }
    if (bit%8)return false;
    uint64_t offset=btf_member_bit_offset(native,i)/8;
    unsigned member=btf_members(native)[i].type;
    int64_t size=btf__resolve_size(types.image.data,member);
    if (size<0 || offset>uint64_t(bytes) || uint64_t(size)>uint64_t(bytes)-offset)return false;
    for (auto span:bitSpans)if (offset*8<span.second && span.first<(offset+uint64_t(size))*8)return false;
    bool found=false;
    for (unsigned j=0;j<record->getNumElements();++j)
      if (!occupied[j] && layout->getElementOffset(j)==offset &&
          matchesStorage(types,record->getElementType(j),member)) {
        occupied[j]=true;found=true;break;
      }
    if (!found)return false;
    spans.push_back({offset,offset+uint64_t(size)});
  }
  for (unsigned i=0;i<record->getNumElements();++i)if (!occupied[i]) {
    Type *padding=record->getElementType(i);
    while (auto *array=dyn_cast<ArrayType>(padding))padding=array->getElementType();
    // Clang can represent unnamed integer bitfield storage as a whole
    // integer element, not only byte arrays. Every native member matched
    // above; the remaining integer span must be disjoint from all of them.
    // This is padding representation, never a pointer or field capability.
    if (!padding->isIntegerTy())return false;
    uint64_t start=layout->getElementOffset(i);
    uint64_t end=start+types.layout.getTypeAllocSize(record->getElementType(i)).getFixedValue();
    for (auto span:spans)if (start<span.second && span.first<end)return false;
  }
  return true;
}
static unsigned sourceStorageRoots(Module &module,ImageTypes &types,
                                   DenseMap<GlobalVariable *,Address> &facts,bool debugRecords=false) {
  unsigned count=0;
  for (GlobalVariable &global:module.globals()) {
    if (global.isDeclaration() || global.getSection()==".ksyms" ||
        global.getAddressSpace()!=0)continue;
    auto ids=types.image.find(BTF_KIND_VAR,global.getName());
    if (ids.size()!=1) {
      if(!debugRecords)continue;
      SmallVector<DIGlobalVariableExpression *,2> descriptions;ebpfos::sourceGlobalDebug(global,descriptions);
      unsigned id=0;bool matched=!descriptions.empty();
      for(auto *expression:descriptions) {
        unsigned candidate=types.debugStorageRecord(expression->getVariable()->getType());
        matched &= expression->getExpression()->getNumElements()==0 && candidate;
        if(id && candidate) {std::set<std::pair<unsigned,unsigned>> seen;
          matched &= types.sameStorage(id,candidate,seen);}
        id=candidate;
      }
      if(matched && matchesStorage(types,global.getValueType(),id)) {
        facts[&global]={id,0};++count;
      }
      continue;
    }
    if (types.declarationTags.count(ids[0]))continue;
    unsigned id=types.image.type(ids[0])->type;
    auto *native=types.image.type(types.image.strip(id));
    if (!native || !(btf_is_array(native) || btf_is_struct(native) || btf_is_union(native)) ||
        !matchesStorage(types,global.getValueType(),id))continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;ebpfos::sourceGlobalDebug(global,descriptions);
    bool matches=!descriptions.empty();
    for (auto *expression:descriptions)
      matches &= expression->getExpression()->getNumElements()==0 &&
          types.describesParameter(id,expression->getVariable()->getType());
    if (!matches)continue;
    facts[&global]={id,0};++count;
  }
  return count;
}
// Constant-expression GEPs are ordinary LLVM address operations too. They
// occur directly in global-field load/store operands and have no instruction
// on which to attach a fact. Resolve them with the same offset/width rules.
static inline std::optional<Address> constantAddress(ImageTypes &types,Value *value,
                                             const DenseMap<Value *,Address> &facts) {
  auto found=facts.find(value);if (found!=facts.end())return found->second;
  auto *expression=dyn_cast_or_null<ConstantExpr>(value);
  if (!expression || !types.addressValue(expression->getType()))return std::nullopt;
  if (auto *gep=dyn_cast<GEPOperator>(expression)) {
    APInt offset(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if (!gep->accumulateConstantOffset(types.layout,offset) || !offset.isSignedIntN(64))return std::nullopt;
    auto result=constantAddress(types,gep->getPointerOperand(),facts);
    int64_t next;
    if (result && !__builtin_add_overflow(result->offset,offset.getSExtValue(),&next)) {
      result->offset=next;return result;
    }
  } else if ((expression->getOpcode()==Instruction::BitCast ||
              expression->getOpcode()==Instruction::PtrToInt ||
              expression->getOpcode()==Instruction::IntToPtr) &&
             types.addressValue(expression->getOperand(0)->getType()))
    return constantAddress(types,expression->getOperand(0),facts);
  else if (expression->getOpcode()==Instruction::Add || expression->getOpcode()==Instruction::Sub) {
    auto *constant=dyn_cast<ConstantInt>(expression->getOperand(1));
    if (!constant || !constant->getValue().isSignedIntN(64))return std::nullopt;
    auto result=constantAddress(types,expression->getOperand(0),facts);
    if (!result)return std::nullopt;
    int64_t next;bool overflow=expression->getOpcode()==Instruction::Add ?
        __builtin_add_overflow(result->offset,constant->getSExtValue(),&next) :
        __builtin_sub_overflow(result->offset,constant->getSExtValue(),&next);
    if (!overflow) {result->offset=next;return result;}
  }
  return std::nullopt;
}
#endif
