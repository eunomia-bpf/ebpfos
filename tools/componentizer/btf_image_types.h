// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Shared source BTF/debug matching. These are source type descriptions, not
// verifier provenance, bounds, ownership, or permission to call a function.
#include "btf_image.h"
#include "native_set/static_data_identity.h"
#include "../../kernel/kernel/ebpfos/function_layout.h"
#include "btf/array_storage_segments.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/ErrorHandling.h"
#include <optional>
#include <tuple>
namespace ebpfos {
using namespace llvm;
struct Address {
  unsigned object;
  int64_t offset;
  bool operator==(const Address &other) const {
    return object == other.object && offset == other.offset;
  }
  bool operator!=(const Address &other) const { return !(*this == other); }
};

class ImageTypes {
  std::map<std::string,native_set::StaticDataIdentities> storageImages;
public:
  const native_set::StaticDataIdentities &storageIdentities(const char *path) {
    return storageImages.try_emplace(path ? path : "",path).first->second;
  }
  ebpfos::BTF image;
  const DataLayout &layout;
  DenseMap<DIType *, unsigned> debugIds;
  std::set<unsigned> declarationTags;
  std::set<unsigned> functionSignatureTags;
  std::map<unsigned,unsigned> alignmentCache;
  std::map<std::pair<unsigned,unsigned>,std::vector<unsigned>> wrappers;
  struct DescriptionMismatch { unsigned type; DIType *description; };
  std::optional<DescriptionMismatch> *descriptionFailure=nullptr;
  std::vector<unsigned> pointers;
  std::map<unsigned,std::vector<unsigned>> recordPointers;
  DenseMap<DIType *,unsigned> enclosingIds;
  ImageTypes(const char *path, const DataLayout &dl, bool required=true) : image(path), layout(dl) {
    if (!image.data) {
      if(required)report_fatal_error(Twine(image.error));
      return;
    }
    if (btf__pointer_size(image.data) != layout.getPointerSize(0)) {
      image.error="BTF and LLVM pointer storage sizes differ";
      if(required)report_fatal_error(Twine(image.error));
      return;
    }
    std::map<unsigned,unsigned> directAlignments;
    for (unsigned id=1; id<btf__type_cnt(image.data); ++id) {
      auto *type=image.type(id);
      if (btf_is_decl_tag(type)) {
        unsigned alignment=cell_abi_decl_alignment(image.data,type);
        if(alignment && alignment!=~0u) {
          auto [where,fresh]=directAlignments.emplace(type->type,alignment);
          if(!fresh && where->second!=alignment)declarationTags.insert(type->type);
          continue;
        }
        declarationTags.insert(type->type);
        // resolve_btfids adds this function-level registration marker. It
        // does not change a C parameter type or grant a pointer contract.
        // Parameter tags, value tags and other annotations remain unsupported.
        bool registration = !btf_kflag(type) &&
            btf_decl_tag(type)->component_idx == -1 &&
            image.name(id) == "bpf_kfunc";
        if (!registration) functionSignatureTags.insert(type->type);
      }
      if (btf_is_ptr(type)) pointers.push_back(id);
      if (btf_is_ptr(type) || btf_is_const(type) || btf_is_volatile(type) ||
          btf_is_restrict(type)) wrappers[{btf_kind(type),type->type}].push_back(id);
    }
    for (unsigned id:pointers)
      recordPointers[image.strip(image.type(id)->type)].push_back(id);
  }
  unsigned abiAlignment(unsigned id) {
    auto [where,fresh]=alignmentCache.emplace(id,0);
    if(fresh)where->second=cell_abi_type_alignment(image.data,id);
    return where->second;
  }
  static unsigned sourceAlignment(DIType *type,bool *other=nullptr) {
    unsigned result=0;
    Metadata *raw=nullptr;
    if(auto *derived=dyn_cast<DIDerivedType>(type))raw=derived->getRawAnnotations();
    if(auto *record=dyn_cast<DICompositeType>(type))raw=record->getRawAnnotations();
    if(auto *tags=dyn_cast_or_null<MDNode>(raw)) {
      for(auto &operand:tags->operands()) {
        auto *pair=dyn_cast_or_null<MDNode>(operand.get());
        if(!pair || pair->getNumOperands()!=2) {if(other)*other=true;continue;}
        auto *key=dyn_cast<MDString>(pair->getOperand(0));
        auto *text=dyn_cast<MDString>(pair->getOperand(1));
        if(!key || !text || key->getString()!="btf_decl_tag") {
          if(other)*other=true;
          continue;
        }
        unsigned alignment=cell_abi_alignment_tag(text->getString().str().c_str());
        if(!alignment && other)*other=true;
        if(alignment==~0u || (result && alignment && result!=alignment))return ~0u;
        if(alignment)result=alignment;
      }
    } else if(raw && other)*other=true;
    return result;
  }
  bool alignmentAgrees(unsigned id,DIType *source) {
    unsigned alignment=abiAlignment(id),described=sourceAlignment(source);
    // Untagged aliases inherit their base alignment; the base comparison
    // below retains that contract rather than requiring a duplicate tag.
    return alignment!=~0u && described!=~0u &&
        (!alignment || !described || alignment==described);
  }
  static bool hasOtherTypeAnnotations(DIType *type) {
    bool other=false;
    return sourceAlignment(type,&other)==~0u || other;
  }
  bool valid() const { return image.data && image.error.empty(); }
  // Synchronization annotations describe the unchanged source context, not
  // an argument's pointer role. Preserve them while independently deriving
  // checked memory preconditions. Unknown/value/parameter tags still refuse.
  bool hasFunctionArgumentContracts(unsigned id) const {
    if (!functionSignatureTags.count(id))return false;
    auto found=image.storageDeclTags.find(id);
    if (found==image.storageDeclTags.end())return true;
    for (auto [flag,index,name]:found->second) {
      StringRef tag(name);
      bool context=index==-1 && !flag &&
          btf_context_transfer(btf_context_decode(tag.data(),tag.size()).operation);
      unsigned scalarTail=cell_variadic_scalar_tail(image.data,image.type(id));
      bool tail=index==-1 && !flag && scalarTail && scalarTail!=~0U &&
          cell_variadic_scalar_tail_tag(name.c_str())==scalarTail;
      // The anonymous-prefix fact supplies no fixed-parameter pointer role.
      if (!(index==-1 && !flag && tag=="bpf_kfunc") && !context && !tail)return true;
    }
    return false;
  }
  unsigned one(unsigned kind, StringRef name, uint64_t bits=0) {
    unsigned result=0;
    for (unsigned id:image.find(kind,name)) {
      int64_t size=btf__resolve_size(image.data,id);
      if (bits && (size<0 || uint64_t(size)*8!=bits)) continue;
      if (result) return 0;
      result=id;
    }
    return result;
  }
  unsigned wrapper(unsigned kind, unsigned base) {
    auto found=wrappers.find({kind,base});
    return found!=wrappers.end() && found->second.size()==1 ? found->second[0] : 0;
  }
  // BTF retains parameter names in FUNC_PROTO nodes; DISubroutineType does
  // not. Distinct native IDs with the same callback signature therefore
  // need not be distinct source types. Preserve every type/qualifier/tag,
  // and compare record identities rather than equating records by layout.
  bool equivalent(unsigned a,unsigned b,std::set<std::pair<unsigned,unsigned>> seen={}) const {
    if (a==b)return true;
    if (!a || !b)return false;
    if (!seen.insert({a,b}).second)return true;
    auto *left=image.type(a),*right=image.type(b);
    if (btf_kind(left)!=btf_kind(right) || image.name(a)!=image.name(b))return false;
    // Appended callable-table BTF may repeat an identical primitive. IDs
    // alone do not distinguish its value ABI; retain every storage/encoding
    // bit,including offset and width. Record identities remain distinct.
    if (btf_is_int(left))
      return left->size==right->size && btf_int_encoding(left)==btf_int_encoding(right) &&
          btf_int_offset(left)==btf_int_offset(right) && btf_int_bits(left)==btf_int_bits(right);
    if (btf_is_func_proto(left)) {
      if (btf_vlen(left)!=btf_vlen(right) || !equivalent(left->type,right->type,seen))return false;
      for (unsigned i=0;i<btf_vlen(left);++i)
        if (!equivalent(btf_params(left)[i].type,btf_params(right)[i].type,seen))return false;
      return true;
    }
    if (btf_is_ptr(left) || btf_is_const(left) || btf_is_volatile(left) ||
        btf_is_restrict(left) || btf_is_typedef(left) || btf_is_type_tag(left))
      return equivalent(left->type,right->type,seen);
    return false;
  }
  // Keep storage producer matching and call contracts on the same complete
  // native graph comparison; neither comparison grants pointer authority.
  bool sameStorage(unsigned a,unsigned b,
                   std::set<std::pair<unsigned,unsigned>> &seen) {
    return image.sameGraph(a,b,seen);
  }
  static std::vector<std::string> pointerTags(DIDerivedType *type) {
    std::vector<std::string> result;
    if (auto *annotations=dyn_cast_or_null<MDNode>(type->getRawAnnotations()))
      for (const MDOperand &annotation:annotations->operands()) {
        auto *node=dyn_cast_or_null<MDNode>(annotation.get());
        if (!node || node->getNumOperands()!=2)continue;
        auto *kind=dyn_cast<MDString>(node->getOperand(0));
        auto *value=dyn_cast<MDString>(node->getOperand(1));
        if (kind && value && kind->getString()=="btf_type_tag")result.push_back(value->getString().str());
      }
    return result;
  }
  bool describes(unsigned id,DIType *source) {
    std::set<std::pair<unsigned,DIType *>> seen;
    return describes(id,source,seen);
  }
  // A generated native-ABI parameter is identified by its unique FUNC and
  // argument index, rather than inferred from a value's debug spelling.
  // Keep every available source field and qualifier checked, but permit the
  // source graph to stop at a nested forward declaration. The stock checker
  // resolves the named outer record and supplies its actual native layout.
  bool describesParameter(unsigned id,DIType *source) {
    std::set<std::pair<unsigned,DIType *>> seen;
    return describes(id,source,seen,true);
  }
  bool describes(unsigned id,DIType *source,
                 std::set<std::pair<unsigned,DIType *>> &seen,
                 bool parameter=false, bool exactTags=false) {
    bool matches=describesImpl(id,source,seen,parameter,exactTags);
    // Capture the innermost failed comparison, before its pointer/record/
    // prototype parents unwind. This explains an existing refusal only.
    if(!matches && descriptionFailure && !*descriptionFailure)
      *descriptionFailure=DescriptionMismatch{id,source};
    return matches;
  }
  std::optional<DescriptionMismatch> describeMismatch(unsigned id,DIType *source,
                 bool parameter=false,bool exactTags=false) {
    std::optional<DescriptionMismatch> result;
    auto *previous=descriptionFailure;descriptionFailure=&result;
    std::set<std::pair<unsigned,DIType *>> seen;
    describes(id,source,seen,parameter,exactTags);
    descriptionFailure=previous;
    return result;
  }
  bool describesImpl(unsigned id,DIType *source,
                 std::set<std::pair<unsigned,DIType *>> &seen,
                 bool parameter, bool exactTags) {
    if (!id)return !source;
    if (!source)return false;
    if (!seen.insert({id,source}).second)return true;
    auto *native=image.type(id);
    auto *derived=dyn_cast<DIDerivedType>(source);
    unsigned tag=source->getTag();
    if((btf_is_struct(native) || btf_is_union(native) || btf_is_typedef(native)) &&
        !alignmentAgrees(id,source))return false;
    if (btf_is_ptr(native)) {
      if (!derived || tag!=dwarf::DW_TAG_pointer_type ||
          source->getSizeInBits()!=layout.getPointerSizeInBits(0))return false;
      std::vector<std::string> tags;
      auto pointee=[&](auto &&self,unsigned next,DIType *description)->bool {
        if (!next)return !description;
        auto *type=image.type(next);
        if (btf_is_type_tag(type)) {
          tags.push_back(image.name(next));return self(self,type->type,description);
        }
        if (btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type)) {
          auto *qualifier=dyn_cast_or_null<DIDerivedType>(description);
          unsigned expected=btf_is_const(type) ? dwarf::DW_TAG_const_type :
              btf_is_volatile(type) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
          return qualifier && qualifier->getTag()==expected && self(self,type->type,qualifier->getBaseType());
        }
        return describes(next,description,seen,parameter,exactTags);
      };
      auto sourceTags=pointerTags(derived);
      return pointee(pointee,native->type,derived->getBaseType()) &&
          (tags==sourceTags || (parameter && !exactTags && sourceTags.empty()));
    }
    if (btf_is_typedef(native) || btf_is_const(native) || btf_is_volatile(native) || btf_is_restrict(native)) {
      unsigned expected=btf_is_typedef(native) ? dwarf::DW_TAG_typedef :
          btf_is_const(native) ? dwarf::DW_TAG_const_type :
          btf_is_volatile(native) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
      return derived && tag==expected && (!btf_is_typedef(native) || source->getName()==image.name(id)) &&
          describes(native->type,derived->getBaseType(),seen,parameter,exactTags);
    }
    if (btf_is_struct(native) || btf_is_union(native) || btf_is_fwd(native)) {
      bool isUnion=btf_is_union(native) || (btf_is_fwd(native) && btf_kflag(native));
      auto *record=dyn_cast<DICompositeType>(source);
      if (!record || tag!=(isUnion ? dwarf::DW_TAG_union_type : dwarf::DW_TAG_structure_type) ||
          source->getName()!=image.name(id))return false;
      // A unit declares the records its code reaches only through farther
      // pointers, marked artificial (whole_kernel/unit_debug_types.h). As for
      // a generated parameter's nested declaration, the native graph supplies
      // their layout, and the outer record's match remains unique.
      if ((parameter || (source->getFlags() & DINode::FlagArtificial)) &&
          source->isForwardDecl() && !btf_is_fwd(native))
        return !source->getSizeInBits() && record->getElements().empty();
      if (source->isForwardDecl()!=btf_is_fwd(native))return false;
      if (btf_is_fwd(native))return true;
      if (source->getSizeInBits()!=native->size*8)return false;
      SmallVector<DIDerivedType *,16> members;
      for (auto *element:record->getElements())
        if (auto *member=dyn_cast<DIDerivedType>(element))
          if (member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember())members.push_back(member);
      if (members.size()!=btf_vlen(native))return false;
      for (unsigned i=0;i<members.size();++i) {
        auto *member=members[i];auto field=btf_members(native)[i];
        unsigned bits=btf_member_bitfield_size(native,i);
        int64_t size=btf__resolve_size(image.data,field.type);
        if (member->getName()!=btf__name_by_offset(image.data,field.name_off) ||
            member->getOffsetInBits()!=btf_member_bit_offset(native,i) || size<0 ||
            member->getSizeInBits()!=(bits ? bits : uint64_t(size)*8) ||
            !describes(field.type,member->getBaseType(),seen,parameter,exactTags))return false;
      }
      return true;
    }
    if (btf_is_func_proto(native)) {
      auto *signature=dyn_cast<DISubroutineType>(source);
      if (!signature)return false;
      auto parameters=signature->getTypeArray();
      if (parameters.size()!=btf_vlen(native)+1)return false;
      for (unsigned i=0;i<parameters.size();++i)
        if (!describes(i ? btf_params(native)[i-1].type : native->type,
                       dyn_cast_or_null<DIType>(parameters[i]),seen,parameter,exactTags))return false;
      return true;
    }
    if (btf_is_array(native)) {
      auto *array=dyn_cast<DICompositeType>(source);
      if (!array || tag!=dwarf::DW_TAG_array_type || array->getElements().empty())return false;
      if(array->getElements().size()==1) {
        auto *range=dyn_cast_or_null<DISubrange>(array->getElements()[0]);
        auto *count=range?range->getCount().dyn_cast<ConstantInt *>():nullptr;
        bool flexible=parameter && count && count->isMinusOne() &&
            !source->getSizeInBits() && !btf_array(native)->nelems;
        if(flexible || (count && count->isZero() && !btf_array(native)->nelems))
          return describes(btf_array(native)->type,array->getBaseType(),seen,parameter,exactTags);
      }
      // BTF uses physical array counts, while DWARF can retain several C
      // dimensions. Compare their complete extent without changing C uses.
      unsigned element=id;uint64_t nativeCount=1,sourceCount=1;
      std::set<unsigned> nativeArrays;
      for(;;) {
        auto *layer=image.type(element);if(!layer)return false;
        if(!btf_is_array(layer))break;
        if(!nativeArrays.insert(element).second)return false;
        auto *a=btf_array(layer);
        if(!a->nelems) {
          if(array->getElements().size()!=1)return false;
          auto *range=dyn_cast_or_null<DISubrange>(array->getElements()[0]);
          auto *count=range?range->getCount().dyn_cast<ConstantInt *>():nullptr;
          return count && !count->isNegative() && count->getValue().isIntN(32) &&
              count->getZExtValue()==btf_array(native)->nelems &&
              describes(btf_array(native)->type,array->getBaseType(),seen,parameter,exactTags);
        }
        if(__builtin_mul_overflow(nativeCount,uint64_t(a->nelems),&nativeCount))return false;
        element=a->type;
      }
      DIType *leaf=source;
      SmallPtrSet<DIType *,8> sourceArrays;
      while(auto *a=dyn_cast_or_null<DICompositeType>(leaf)) {
        if(a->getTag()!=dwarf::DW_TAG_array_type)break;
        if(!sourceArrays.insert(a).second || a->getElements().empty())return false;
        for(auto *node:a->getElements()) {
          auto *range=dyn_cast_or_null<DISubrange>(node);
          auto *count=range?range->getCount().dyn_cast<ConstantInt *>():nullptr;
          if(!count || count->isNegative() || count->isZero() ||
              count->getValue().getActiveBits()>32 ||
              __builtin_mul_overflow(sourceCount,count->getZExtValue(),&sourceCount))return false;
        }
        leaf=a->getBaseType();
      }
      return nativeCount==sourceCount && describes(element,leaf,seen,parameter,exactTags);
    }
    if (btf_is_enum(native) || btf_is_enum64(native)) {
      auto *enumeration=dyn_cast<DICompositeType>(source);
      if (!enumeration || tag!=dwarf::DW_TAG_enumeration_type ||
          source->getName()!=image.name(id) || source->getSizeInBits()!=native->size*8 ||
          enumeration->getElements().size()!=btf_vlen(native))return false;
      for (unsigned i=0;i<btf_vlen(native);++i) {
        auto *value=dyn_cast_or_null<DIEnumerator>(enumeration->getElements()[i]);
        unsigned name=btf_is_enum(native) ? btf_enum(native)[i].name_off : btf_enum64(native)[i].name_off;
        uint64_t number=btf_is_enum(native) ?
            (btf_kflag(native) ? uint64_t(int64_t(btf_enum(native)[i].val)) : uint32_t(btf_enum(native)[i].val)) :
            uint64_t(btf_enum64(native)[i].val_lo32) | uint64_t(btf_enum64(native)[i].val_hi32)<<32;
        if (!value || value->getName()!=btf__name_by_offset(image.data,name) ||
            value->getValue().getBitWidth()>64 ||
            (btf_kflag(native) ? uint64_t(value->getValue().getSExtValue()) : value->getValue().getZExtValue())!=number)return false;
      }
      return true;
    }
    return equivalent(fromDebug(source),id);
  }
  // A container view needs a complete, uniquely matched enclosing record.
  // Nested forward declarations carry no fields to contradict native BTF;
  // all present fields, qualifiers and pointer tags must still match. This
  // describes storage only and never grants pointer trust or write authority.
  unsigned enclosingRecord(DIType *source) {
    auto cached=enclosingIds.find(source);
    if(cached!=enclosingIds.end())return cached->second;
    enclosingIds[source]=0;
    auto *pointer=dyn_cast_or_null<DIDerivedType>(source);
    if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getSizeInBits()!=layout.getPointerSizeInBits(0))return 0;
    DIType *target=pointer->getBaseType();
    while(auto *qualifier=dyn_cast_or_null<DIDerivedType>(target)) {
      unsigned tag=qualifier->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return 0;
      target=qualifier->getBaseType();
    }
    auto *record=dyn_cast_or_null<DICompositeType>(target);
    if(!record || record->isForwardDecl() || !record->getSizeInBits() ||
        record->getTag()!=dwarf::DW_TAG_structure_type)return 0;
    unsigned result=0;
    for(unsigned id:image.find(BTF_KIND_STRUCT,record->getName())) {
      auto found=recordPointers.find(id);
      if(found==recordPointers.end())continue;
      bool matched=false;
      for(unsigned native:found->second) {
        std::set<std::pair<unsigned,DIType *>> seen;
        matched |= describes(native,source,seen,true,true);
      }
      if(!matched)continue;
      if(result) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(!sameStorage(result,id,seen))return 0;
      } else result=id;
    }
    enclosingIds[source]=result;
    return result;
  }
  // A source global can outlive its native BTF VAR entry after optimization.
  // Its complete record declaration still identifies storage. Match every
  // present field/prototype/tag; nested pointer forward declarations supply
  // identity, never a fabricated allocation or callee.
  unsigned debugStorageRecord(DIType *source) {
    while(auto *qualifier=dyn_cast_or_null<DIDerivedType>(source)) {
      unsigned tag=qualifier->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
         tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return 0;
      source=qualifier->getBaseType();
    }
    auto *record=dyn_cast_or_null<DICompositeType>(source);
    if(!record || record->isForwardDecl() || !record->getSizeInBits() ||
       (record->getTag()!=dwarf::DW_TAG_structure_type && record->getTag()!=dwarf::DW_TAG_union_type))return 0;
    unsigned kind=record->getTag()==dwarf::DW_TAG_union_type ? BTF_KIND_UNION : BTF_KIND_STRUCT;
    unsigned result=0;
    for(unsigned id:image.find(kind,record->getName())) {
      std::set<std::pair<unsigned,DIType *>> seen;
      if(declarationTags.count(id) || !describes(id,source,seen,true,true))continue;
      if(result)return 0;
      result=id;
    }
    return result;
  }
  // LLVM attaches BTF type tags to the pointer, while native BTF nests them
  // among pointee qualifiers. Compare both representations without dropping
  // qualifiers or inventing a tag from a spelling.
  bool pointeeDescription(unsigned id, DIType *source,
                          std::vector<std::string> &tags,
                          std::set<unsigned> seen={}) {
    if (!id)return !source;
    if (!seen.insert(id).second)return false;
    auto *type=image.type(id);
    if (btf_is_type_tag(type)) {
      tags.push_back(image.name(id));
      return pointeeDescription(type->type,source,tags,seen);
    }
    if (btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type)) {
      auto *derived=dyn_cast_or_null<DIDerivedType>(source);
      unsigned tag=btf_is_const(type) ? dwarf::DW_TAG_const_type :
          btf_is_volatile(type) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
      return derived && derived->getTag()==tag &&
          pointeeDescription(type->type,derived->getBaseType(),tags,seen);
    }
    return describes(id,source);
  }
  unsigned fromDebug(DIType *type) {
    if (!type) return 0;
    auto cached=debugIds.find(type);
    if (cached!=debugIds.end()) return cached->second;
    debugIds[type]=0;
    unsigned id=0,tag=type->getTag();
    if (tag==dwarf::DW_TAG_structure_type || tag==dwarf::DW_TAG_union_type) {
      unsigned kind=type->isForwardDecl() ? BTF_KIND_FWD :
          tag==dwarf::DW_TAG_structure_type ? BTF_KIND_STRUCT : BTF_KIND_UNION;
      // Names and storage sizes do not identify a C record: different CUs
      // can declare same-name records, and lost debug fields can preserve
      // the original size. Match the full graph before seeding value facts.
      for (unsigned candidate:image.find(kind,type->getName())) {
        if (!describes(candidate,type))continue;
        if (id) {id=0;break;}
        id=candidate;
      }
    }
    else if (tag==dwarf::DW_TAG_enumeration_type) {
      id=one(BTF_KIND_ENUM,type->getName(),type->getSizeInBits());
      unsigned wide=one(BTF_KIND_ENUM64,type->getName(),type->getSizeInBits());
      if (wide)id=id ? 0 : wide;
    } else if (auto *signature=dyn_cast<DISubroutineType>(type)) {
      auto params=signature->getTypeArray();
      for (unsigned candidate:image.find(BTF_KIND_FUNC_PROTO,"")) {
        auto *proto=image.type(candidate);
        if (params.size()!=btf_vlen(proto)+1)continue;
        bool same=true;
        for (unsigned i=0;i<params.size();++i) {
          auto *source=dyn_cast_or_null<DIType>(params[i]);
          unsigned native=i ? btf_params(proto)[i-1].type : proto->type;
          unsigned described=fromDebug(source);
          if ((source && !described) || !equivalent(described,native)) {same=false;break;}
        }
        if (!same)continue;
        if (id && !equivalent(id,candidate)) {id=0;break;}
        id=candidate;
      }
    } else if (tag==dwarf::DW_TAG_array_type) {
      auto *array=dyn_cast<DICompositeType>(type);
      auto elements=array->getElements();
      auto *range=elements.size()==1 ? dyn_cast_or_null<DISubrange>(elements[0]) : nullptr;
      auto *count=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
      unsigned base=fromDebug(array->getBaseType());
      if (base && count && count->getValue().isIntN(32))
        for (unsigned candidate:image.find(BTF_KIND_ARRAY,"")) {
          auto *native=btf_array(image.type(candidate));
          if (native->type!=base || native->nelems!=count->getZExtValue())continue;
          if (id) {id=0;break;}
          id=candidate;
        }
    }
    else if (auto *derived=dyn_cast<DIDerivedType>(type)) {
      unsigned base=fromDebug(derived->getBaseType());
      if (tag==dwarf::DW_TAG_typedef) {
        // A same-name alias must not bypass its underlying record graph.
        for (unsigned candidate:image.find(BTF_KIND_TYPEDEF,type->getName())) {
          if (!describes(candidate,type))continue;
          if (id) {id=0;break;}
          id=candidate;
        }
      }
      else if (tag==dwarf::DW_TAG_pointer_type &&
          type->getSizeInBits()==layout.getPointerSizeInBits(0)) {
        auto sourceTags=pointerTags(derived);
        if (sourceTags.empty() && (base || !derived->getBaseType()))
          id=wrapper(BTF_KIND_PTR,base);
        if (!id)for (unsigned pointer:pointers) {
          std::vector<std::string> nativeTags;
          if (!pointeeDescription(image.type(pointer)->type,derived->getBaseType(),nativeTags) ||
              sourceTags!=nativeTags)continue;
          if (id && !equivalent(id,pointer)) {id=0;break;}
          id=pointer;
        }
      }
      else if (base && tag==dwarf::DW_TAG_const_type) id=wrapper(BTF_KIND_CONST,base);
      else if (base && tag==dwarf::DW_TAG_volatile_type) id=wrapper(BTF_KIND_VOLATILE,base);
      else if (base && tag==dwarf::DW_TAG_restrict_type) id=wrapper(BTF_KIND_RESTRICT,base);
    } else if (auto *basic=dyn_cast<DIBasicType>(type)) {
      unsigned encoding=basic->getEncoding();
      bool floating=encoding==dwarf::DW_ATE_float;
      bool sign=encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_signed_char;
      bool boolean=encoding==dwarf::DW_ATE_boolean;
      for (unsigned candidate:image.find(floating ? BTF_KIND_FLOAT : BTF_KIND_INT,type->getName())) {
        auto *native=image.type(candidate);
        if (native->size*8!=type->getSizeInBits())continue;
        if (!floating && (bool(btf_int_encoding(native)&BTF_INT_SIGNED)!=sign ||
            bool(btf_int_encoding(native)&BTF_INT_BOOL)!=boolean))continue;
        if (id && !equivalent(id,candidate)) {id=0;break;}
        id=candidate;
      }
    }
    debugIds[type]=id;
    return id;
  }
  bool addressValue(Type *type) const {
    return (type->isPointerTy() && type->getPointerAddressSpace()==0) ||
        type->isIntegerTy(layout.getPointerSizeInBits(0));
  }
  std::optional<Address> pointer(unsigned id, Type *value) const {
    auto *type=image.type(image.strip(id));
    if (!type || !btf_is_ptr(type) || !addressValue(value)) return std::nullopt;
    return Address{type->type,0};
  }
  // An exact field boundary is useful only when overlapping alternatives
  // agree. Bitfield storage and partial accesses are not whole pointer loads.
  std::optional<unsigned> field(unsigned id, int64_t offset, unsigned bytes,
                                 std::set<unsigned> seen={}) const {
    if (offset<0 || !seen.insert(id).second) return std::nullopt;
    auto *type=image.type(image.strip(id));
    if (!type) return std::nullopt;
    if (!offset && !btf_is_struct(type) && !btf_is_union(type) && !btf_is_array(type) &&
        (!bytes || btf__resolve_size(image.data,id)==bytes)) return id;
    if (!offset && !bytes) return id;
    if (btf_is_array(type)) {
      auto *array=btf_array(type);int64_t size=btf__resolve_size(image.data,array->type);
      if (size<=0 || uint64_t(offset/size)>=array->nelems) return std::nullopt;
      return field(array->type,offset%size,bytes,seen);
    }
    if (!btf_is_struct(type) && !btf_is_union(type)) return std::nullopt;
    std::optional<unsigned> result;
    for (unsigned index=0; index<btf_vlen(type); ++index) {
      if (btf_member_bitfield_size(type,index)) continue;
      unsigned bits=btf_member_bit_offset(type,index);
      if (bits%8 || int64_t(bits/8)>offset) continue;
      unsigned member=btf_members(type)[index].type;
      int64_t size=btf__resolve_size(image.data,member), delta=offset-bits/8;
      if (size<0 || delta>=size) continue;
      auto candidate=field(member,delta,bytes,seen);
      if (!candidate) continue;
      if (result && *result!=*candidate) return std::nullopt;
      result=candidate;
    }
    return result;
  }
};
} // namespace ebpfos
