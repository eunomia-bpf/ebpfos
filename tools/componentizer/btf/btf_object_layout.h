// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "../idioms/source_initializer_witnesses.h"
namespace ebpfos {
// Retained SROA locations describe a scalar member inside the original C
// object. Project only an exact integer member; keep the full witness intact.
inline llvm::DIType *scalarSourceFragment(llvm::DIType *type,uint64_t offset,
    uint64_t bits,std::set<llvm::DIType *> seen={}) {
  using namespace llvm;
  if(!type || !seen.insert(type).second)return nullptr;
  if(auto *derived=dyn_cast<DIDerivedType>(type)) {
    if(derived->getTag()!=dwarf::DW_TAG_typedef || ImageTypes::hasOtherTypeAnnotations(derived) ||
        derived->getDWARFAddressSpace())return nullptr;
    return scalarSourceFragment(derived->getBaseType(),offset,bits,seen);
  }
  if(auto *integer=dyn_cast<DIBasicType>(type)) {
    auto encoding=integer->getEncoding();
    return !offset && integer->getSizeInBits()==bits &&
        (encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_unsigned ||
         encoding==dwarf::DW_ATE_signed_char || encoding==dwarf::DW_ATE_unsigned_char)?type:nullptr;
  }
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type ||
      record->isForwardDecl() || ImageTypes::hasOtherTypeAnnotations(record) ||
      offset>record->getSizeInBits() || bits>record->getSizeInBits()-offset)return nullptr;
  DIType *result=nullptr;unsigned covering=0;
  for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element)) {
    if(member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->getOffsetInBits()>offset || offset-member->getOffsetInBits()>=member->getSizeInBits())continue;
    if(++covering!=1 || member->isBitField() || !member->getAnnotations().empty())return nullptr;
    result=scalarSourceFragment(member->getBaseType(),offset-member->getOffsetInBits(),bits,seen);
  }
  return result;
}


// Embedded objects carry layout; pointer members carry nominal target types.
// The use walk below checks each loaded object's layout before it is accessed.
// Unused pointer targets and callback parameter objects embed no offsets here.
inline bool objectParameterLayout(ImageTypes &types,unsigned id,DIType *source,
    bool pointerTarget=false,bool outer=true,
    std::set<std::tuple<unsigned,DIType *,bool,bool>> *visited=nullptr) {
  std::set<std::tuple<unsigned,DIType *,bool,bool>> local;
  if (!visited)visited=&local;
  if (!id)return !source;
  if (!source)return false;
  if (!visited->insert({id,source,pointerTarget,outer}).second)return true;
  auto *native=types.image.type(id);
  auto *derived=dyn_cast<DIDerivedType>(source);
  unsigned tag=source->getTag();
  // Clang debug information can omit a C typedef retained in native BTF,
  // including bool and scalar aliases inside records. Typedefs are aliases;
  // compare their underlying layout and keep qualifiers/type tags intact.
  if (btf_is_typedef(native))
    return objectParameterLayout(types,native->type,
        derived && tag==dwarf::DW_TAG_typedef ? derived->getBaseType() : source,
        pointerTarget,outer,visited);
  if (derived && tag==dwarf::DW_TAG_typedef)
    return objectParameterLayout(types,id,derived->getBaseType(),pointerTarget,outer,visited);
  if (btf_is_ptr(native)) {
    if (!derived || tag!=dwarf::DW_TAG_pointer_type ||
        source->getSizeInBits()!=types.layout.getPointerSizeInBits(0))return false;
    unsigned next=native->type;
    std::vector<std::string> tags;
    while (next && btf_is_type_tag(types.image.type(next))) {
      tags.push_back(types.image.name(next));next=types.image.type(next)->type;
    }
    auto original=ImageTypes::pointerTags(derived);
    // An array element or record member stores a pointer, not its target's
    // fields. Crossing that stored pointer checks the nominal target; the
    // use walk still checks its full layout before a field access. Direct
    // pointer arguments keep the complete incoming-object comparison.
    // Anonymous targets have no nominal identity and keep their full check.
    bool namedTarget=!types.image.name(types.image.strip(next)).empty();
    return (original.empty() || original==tags) &&
        objectParameterLayout(types,next,derived->getBaseType(),
            pointerTarget || (!outer && namedTarget),outer,visited);
  }
  if (btf_is_const(native) || btf_is_volatile(native) || btf_is_restrict(native)) {
    unsigned expected=btf_is_const(native) ? dwarf::DW_TAG_const_type :
        btf_is_volatile(native) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
    return derived && tag==expected &&
        objectParameterLayout(types,native->type,derived->getBaseType(),pointerTarget,outer,visited);
  }
  if (btf_is_struct(native) || btf_is_union(native) || btf_is_fwd(native)) {
    auto *record=dyn_cast<DICompositeType>(source);
    bool isUnion=btf_is_union(native) || (btf_is_fwd(native) && btf_kflag(native));
    if (!record || tag!=(isUnion ? dwarf::DW_TAG_union_type : dwarf::DW_TAG_structure_type) ||
        source->getName()!=types.image.name(id) || ImageTypes::hasOtherTypeAnnotations(record))return false;
    if (pointerTarget)return true;
    // A source forward declaration embeds no offsets or member layout.
    // Only pointees may be incomplete; the incoming object itself is complete.
    if (!outer && record->isForwardDecl())
      return !source->getSizeInBits() && record->getElements().empty();
    if (btf_is_fwd(native) || record->isForwardDecl() || source->getSizeInBits()!=native->size*8)return false;
    SmallVector<DIDerivedType *,16> members;
    for (auto *element:record->getElements())
      if (auto *member=dyn_cast<DIDerivedType>(element);member &&
          member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember())members.push_back(member);
    if (members.size()!=btf_vlen(native))return false;
    for (unsigned i=0;i<members.size();++i) {
      auto *member=members[i];auto field=btf_members(native)[i];
      unsigned bits=btf_member_bitfield_size(native,i);
      int64_t size=btf__resolve_size(types.image.data,field.type);
      if (member->getName()!=btf__name_by_offset(types.image.data,field.name_off) ||
          member->getOffsetInBits()!=btf_member_bit_offset(native,i) || size<0 ||
          member->getSizeInBits()!=(bits ? bits : uint64_t(size)*8) ||
          !objectParameterLayout(types,field.type,member->getBaseType(),
              btf_is_ptr(types.image.type(types.image.strip(field.type,false))),false,visited))return false;
    }
    return true;
  }
  if (btf_is_array(native)) {
    auto *array=dyn_cast<DICompositeType>(source);
    if (!array || tag!=dwarf::DW_TAG_array_type)return false;
    if (array->getElements().size()==1) {
      auto *range=dyn_cast_or_null<DISubrange>(array->getElements()[0]);
      auto *count=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
      bool flexible=count && count->getValue().isAllOnes() &&
          !source->getSizeInBits() && !btf_array(native)->nelems;
      if(count && (flexible || (count->getValue().isIntN(32) &&
          count->getZExtValue()==btf_array(native)->nelems)))
        return objectParameterLayout(types,btf_array(native)->type,array->getBaseType(),pointerTarget,false,visited);
    }
    // BTF coalesces C array dimensions. Clang describes them either as a
    // subrange list or nested array types. Normalize only fixed, nonempty
    // array layers; compare the complete leaf type with all qualifiers and
    // pointer contracts still present. This changes no access or extent.
    DIType *leaf=source;uint64_t sourceCount=1,nativeCount=1;
    SmallPtrSet<DIType *,8> sourceArrays;
    while(auto *layer=dyn_cast_or_null<DICompositeType>(leaf)) {
      if(layer->getTag()!=dwarf::DW_TAG_array_type)break;
      if(!sourceArrays.insert(layer).second || sourceArrays.size()>64 ||
          layer->getElements().empty())return false;
      for(auto *element:layer->getElements()) {
        auto *range=dyn_cast_or_null<DISubrange>(element);
        auto *count=range ? range->getCount().dyn_cast<ConstantInt *>():nullptr;
        if(!count || count->getValue().getActiveBits()>64 ||
            count->getValue().isNegative() || !count->getZExtValue() ||
            __builtin_mul_overflow(sourceCount,count->getZExtValue(),&sourceCount))return false;
      }
      leaf=layer->getBaseType();
    }
    unsigned element=id;std::set<unsigned> nativeArrays;
    while(auto *layer=types.image.type(element)) {
      if(!btf_is_array(layer))break;
      auto *shape=btf_array(layer);
      if(!nativeArrays.insert(element).second || nativeArrays.size()>64 || !shape->nelems ||
          __builtin_mul_overflow(nativeCount,uint64_t(shape->nelems),&nativeCount))return false;
      element=shape->type;
    }
    int64_t bytes=btf__resolve_size(types.image.data,id);
    if(array->getElements().size()>1 && (bytes<=0 ||
        uint64_t(bytes)>UINT64_MAX/8 || array->getSizeInBits()!=uint64_t(bytes)*8))return false;
    return sourceCount==nativeCount &&
        objectParameterLayout(types,element,leaf,pointerTarget,false,visited);
  }
  if (btf_is_func_proto(native)) {
    auto *signature=dyn_cast<DISubroutineType>(source);
    if (!signature)return false;
    auto params=signature->getTypeArray();
    if (params.size()!=btf_vlen(native)+1)return false;
    for (unsigned i=0;i<params.size();++i)
      if (!objectParameterLayout(types,i ? btf_params(native)[i-1].type : native->type,
          dyn_cast_or_null<DIType>(params[i]),true,false,visited))return false;
    return true;
  }
  if (pointerTarget && (btf_is_enum(native) || btf_is_enum64(native))) {
    // A stored callback pointer embeds no enum value or enum-sized object.
    // Clang may retain only a nominal forward enum for its result/parameters.
    // As for a named record behind that pointer, this describes storage only;
    // an actual call still checks its complete physical ABI separately.
    auto *enumeration=dyn_cast<DICompositeType>(source);
    if (enumeration && tag==dwarf::DW_TAG_enumeration_type &&
        !source->getName().empty() && source->getName()==types.image.name(id) &&
        enumeration->isForwardDecl() && !source->getSizeInBits() &&
        enumeration->getElements().empty() && enumeration->getAnnotations().empty())return true;
  }
  return types.describesParameter(id,source);
}


// Resolve a checked compiled object's nominal input using the same complete
// parameter-layout comparison as its caller. The general debug-type lookup
// also compares unused pointer targets; that is stronger than this layout
// requirement. This fallback selects only an ordinary pointer to one matching
// kernel record, never a qualified pointer or a loaded value's capability.
inline unsigned objectParameterPointer(ImageTypes &types,DIType *source) {
  if(unsigned exact=types.fromDebug(source))
    return objectParameterLayout(types,exact,source) ? exact:0;
  DIType *description=source;
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(description)) {
    if(alias->getTag()!=dwarf::DW_TAG_typedef)break;
    if(!alias->getAnnotations().empty())return 0;
    description=alias->getBaseType();
  }
  auto *pointer=dyn_cast_or_null<DIDerivedType>(description);
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      pointer->getSizeInBits()!=types.layout.getPointerSizeInBits(0) ||
      pointer->getDWARFAddressSpace() || !pointer->getAnnotations().empty())return 0;
  DIType *target=pointer->getBaseType();
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(target)) {
    if(alias->getTag()!=dwarf::DW_TAG_typedef)return 0;
    if(!alias->getAnnotations().empty())return 0;
    target=alias->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(target);
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type ||
      record->isForwardDecl() || !record->getSizeInBits())return 0;
  unsigned result=0,object=0;
  for(unsigned id:types.image.find(BTF_KIND_STRUCT,record->getName())) {
    auto found=types.recordPointers.find(id);if(found==types.recordPointers.end())continue;
    for(unsigned candidate:found->second) {
      auto *native=types.image.type(candidate);unsigned pointee=native->type;
      while(pointee && btf_is_typedef(types.image.type(pointee)))
        pointee=types.image.type(pointee)->type;
      if(pointee!=id || !objectParameterLayout(types,candidate,source))continue;
      // Typedef aliases of one object agree. Distinct record IDs remain
      // ambiguous even when their byte layouts happen to coincide.
      if(result && object!=id)return 0;
      if(!result)result=candidate;
      object=id;
    }
  }
  return result;
}

} // namespace ebpfos
