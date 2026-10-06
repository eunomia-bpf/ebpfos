// SPDX-License-Identifier: GPL-2.0-only
// Recover source type descriptions from matching-image BTF. These descriptions
// are not verifier provenance, allocation bounds, ownership or pointer trust.
#include "function_route/route_btf.h"
#include "plan/koperation_result.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include <optional>
#include <tuple>
using namespace llvm;
namespace {
struct Address {
  unsigned object;
  int64_t offset;
  bool operator==(const Address &other) const {
    return object == other.object && offset == other.offset;
  }
  bool operator!=(const Address &other) const { return !(*this == other); }
};

class ImageTypes {
public:
  ebpfos::BTF image;
  const DataLayout &layout;
  DenseMap<DIType *, unsigned> debugIds;
  std::set<unsigned> declarationTags;
  std::set<unsigned> functionSignatureTags;
  std::map<unsigned,std::set<std::tuple<bool,int32_t,std::string>>> storageDeclTags;
  std::map<std::pair<unsigned,unsigned>,std::vector<unsigned>> wrappers;
  std::vector<unsigned> pointers;
  std::map<unsigned,std::vector<unsigned>> recordPointers;
  DenseMap<DIType *,unsigned> enclosingIds;
  ImageTypes(const char *path, const DataLayout &dl) : image(path), layout(dl) {
    if (!image.data) report_fatal_error(Twine(image.error));
    if (btf__pointer_size(image.data) != layout.getPointerSize(0))
      report_fatal_error("BTF and LLVM pointer storage sizes differ");
    for (unsigned id=1; id<btf__type_cnt(image.data); ++id) {
      auto *type=image.type(id);
      if (btf_is_decl_tag(type)) {
        declarationTags.insert(type->type);
        storageDeclTags[type->type].insert({bool(btf_kflag(type)),
            btf_decl_tag(type)->component_idx,image.name(id)});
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
  // Compare native storage graphs only to recognize duplicate BTF IDs for an
  // enclosing or embedded record. Prototype and pointer identities stay exact.
  bool sameStorage(unsigned a,unsigned b,
                   std::set<std::pair<unsigned,unsigned>> &seen) {
    if(a==b)return true;
    if(!a || !b)return false;
    auto *x=image.type(a),*y=image.type(b);
    if(!x || !y || btf_kind(x)!=btf_kind(y) || btf_vlen(x)!=btf_vlen(y) ||
        btf_kflag(x)!=btf_kflag(y) || image.name(a)!=image.name(b))return false;
    auto left=storageDeclTags.find(a),right=storageDeclTags.find(b);
    if((left==storageDeclTags.end())!=(right==storageDeclTags.end()) ||
        (left!=storageDeclTags.end() && left->second!=right->second))return false;
    if(!seen.insert({a,b}).second)return true;
    if(btf_is_struct(x) || btf_is_union(x)) {
      if(x->size!=y->size)return false;
      for(unsigned i=0;i<btf_vlen(x);++i) {
        auto p=btf_members(x)[i],q=btf_members(y)[i];
        if(p.offset!=q.offset || StringRef(btf__name_by_offset(image.data,p.name_off))!=
            btf__name_by_offset(image.data,q.name_off) || !sameStorage(p.type,q.type,seen))return false;
      }
      return true;
    }
    if(btf_is_array(x)) {
      auto *p=btf_array(x),*q=btf_array(y);
      return p->nelems==q->nelems && sameStorage(p->type,q->type,seen) &&
          sameStorage(p->index_type,q->index_type,seen);
    }
    if(btf_is_ptr(x) || btf_is_typedef(x) || btf_is_const(x) || btf_is_volatile(x) ||
        btf_is_restrict(x) || btf_is_type_tag(x))return sameStorage(x->type,y->type,seen);
    if(btf_is_int(x))return x->size==y->size && btf_int_encoding(x)==btf_int_encoding(y) &&
        btf_int_offset(x)==btf_int_offset(y) && btf_int_bits(x)==btf_int_bits(y);
    if(btf_is_func_proto(x)) {
      if(!sameStorage(x->type,y->type,seen))return false;
      for(unsigned i=0;i<btf_vlen(x);++i)
        if(!sameStorage(btf_params(x)[i].type,btf_params(y)[i].type,seen))return false;
      return true;
    }
    if(btf_is_enum(x) || btf_is_enum64(x)) {
      if(x->size!=y->size)return false;
      for(unsigned i=0;i<btf_vlen(x);++i) {
        unsigned p=btf_is_enum(x)?btf_enum(x)[i].name_off:btf_enum64(x)[i].name_off;
        unsigned q=btf_is_enum(y)?btf_enum(y)[i].name_off:btf_enum64(y)[i].name_off;
        uint64_t v=btf_is_enum(x)?uint32_t(btf_enum(x)[i].val):
            uint64_t(btf_enum64(x)[i].val_hi32)<<32 | btf_enum64(x)[i].val_lo32;
        uint64_t w=btf_is_enum(y)?uint32_t(btf_enum(y)[i].val):
            uint64_t(btf_enum64(y)[i].val_hi32)<<32 | btf_enum64(y)[i].val_lo32;
        if(v!=w || StringRef(btf__name_by_offset(image.data,p))!=
            btf__name_by_offset(image.data,q))return false;
      }
      return true;
    }
    if(btf_is_float(x))return x->size==y->size;
    if(btf_is_fwd(x))return true;
    // Other distinct nodes require existing exact native equivalence.
    return equivalent(a,b);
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
    if (!id)return !source;
    if (!source)return false;
    if (!seen.insert({id,source}).second)return true;
    auto *native=image.type(id);
    auto *derived=dyn_cast<DIDerivedType>(source);
    unsigned tag=source->getTag();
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
      if (parameter && source->isForwardDecl() && !btf_is_fwd(native))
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
      if (!array || tag!=dwarf::DW_TAG_array_type || array->getElements().size()!=1)return false;
      auto *range=dyn_cast_or_null<DISubrange>(array->getElements()[0]);
      auto *count=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
      bool flexible=parameter && count && count->getValue().isAllOnes() &&
          !source->getSizeInBits() && !btf_array(native)->nelems;
      return count && (flexible || (count->getValue().isIntN(32) &&
          count->getZExtValue()==btf_array(native)->nelems)) &&
          describes(btf_array(native)->type,array->getBaseType(),seen,parameter,exactTags);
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
        if (id) {id=0;break;}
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

// Result of the producer's native KOperation FUNC, not a debug-type guess.
// Only r0 (including extractvalue 0 from tied-register outputs) carries it.
static std::optional<Address> koperationResult(ImageTypes &types, Instruction &value) {
  unsigned id=ebpfos::koperationFunction(value);
  auto *function=types.image.type(id);
  if (!id || !function || !btf_is_func(function) ||
      types.functionSignatureTags.count(id))return std::nullopt;
  auto *signature=types.image.type(function->type);
  if (!signature || !btf_is_func_proto(signature))return std::nullopt;
  auto *result=types.image.type(types.image.strip(signature->type,false));
  if (!result || !btf_is_ptr(result))return std::nullopt;
  // Preserve contracts we cannot interpret instead of erasing TYPE_TAGs.
  unsigned target=types.image.strip(result->type,false);
  auto *record=types.image.type(target);
  if (!target || !record || btf__resolve_size(types.image.data,target)<=0 || btf_is_type_tag(record) || btf_is_fwd(record) ||
      types.declarationTags.count(target) || !types.addressValue(value.getType()))return std::nullopt;
  return Address{result->type,0};
}

static std::optional<Address> nativeVariableResult(ImageTypes &types, Instruction &value) {
  auto *call=dyn_cast<CallInst>(&value);
  auto *record=call ? call->getMetadata("ebpfos.btf.native-var-result") : nullptr;
  auto *name=record && record->getNumOperands()==1 ? dyn_cast<MDString>(record->getOperand(0)) : nullptr;
  // Only the actual typed pointer result is seeded. Derivations retain it
  // through full-width conversions; a numeric address helper is not seeded.
  if (!name || !call->getType()->isPointerTy() || !types.addressValue(call->getType()))return std::nullopt;
  auto ids=types.image.find(BTF_KIND_VAR,name->getString());
  if (ids.size()!=1 || types.declarationTags.count(ids[0]))return std::nullopt;
  unsigned id=types.image.type(ids[0])->type;
  auto *pointer=types.image.type(types.image.strip(id,false));
  if (!pointer || !btf_is_ptr(pointer))return std::nullopt;
  unsigned target=types.image.strip(pointer->type,false);
  auto *type=types.image.type(target);
  if (!target || !type || btf__resolve_size(types.image.data,target)<=0 || btf_is_type_tag(type) || btf_is_fwd(type) || types.declarationTags.count(target))return std::nullopt;
  return Address{pointer->type,0};
}

static std::optional<Address> nativeProducedPointer(ImageTypes &types, Instruction &value) {
  if (auto fact=koperationResult(types,value))return fact;
  return nativeVariableResult(types,value);
}

// Use normal LLVM debug nodes so recovered prototypes reach LLVM's BTF
// emitter. Recursive records are cached before their members are imported.
class DebugTypes {
  ImageTypes &types;
  DIBuilder &debug;
  DIFile *file;
  std::map<unsigned,TrackingMDRef> imported;
  std::map<unsigned,TrackingMDRef> nestedPointers;
  std::set<unsigned> visiting;
  std::set<unsigned> invalid;
  bool declaration=false;
  unsigned recordDepth=0;
  void fail() {supported=false;invalid.insert(visiting.begin(),visiting.end());}
  bool invalidGraph(unsigned id,std::set<unsigned> &seen) const {
    if (!id || !seen.insert(id).second)return false;
    if (invalid.count(id))return true;
    auto *type=types.image.type(id);
    if (btf_is_ptr(type) || btf_is_typedef(type) || btf_is_const(type) ||
        btf_is_volatile(type) || btf_is_restrict(type) || btf_is_type_tag(type) || btf_is_func_proto(type))
      if (invalidGraph(type->type,seen))return true;
    if (btf_is_func_proto(type))
      for (unsigned i=0;i<btf_vlen(type);++i)if (invalidGraph(btf_params(type)[i].type,seen))return true;
    if (btf_is_struct(type) || btf_is_union(type))
      for (unsigned i=0;i<btf_vlen(type);++i)if (invalidGraph(btf_members(type)[i].type,seen))return true;
    if (btf_is_array(type))return invalidGraph(btf_array(type)->type,seen);
    return false;
  }
  DIType *pointee(unsigned id, SmallVector<Metadata *,4> &tags) {
    if (!id) return nullptr;
    auto *type=types.image.type(id);
    if (btf_is_type_tag(type)) {
      tags.push_back(MDTuple::get(file->getContext(),{
          MDString::get(file->getContext(),"btf_type_tag"),
          MDString::get(file->getContext(),types.image.name(id))}));
      return pointee(type->type,tags);
    }
    if (btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type)) {
      unsigned tag=btf_is_const(type) ? dwarf::DW_TAG_const_type :
          btf_is_volatile(type) ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
      return debug.createQualifiedType(tag,pointee(type->type,tags));
    }
    // A declaration passes the outer record by pointer. Pointers stored in
    // that record need their names and qualifiers, but their pointees need
    // no layout until a component actually dereferences them. Keep the
    // outer record's image offsets and sizes, and stop only at this second
    // pointer boundary rather than importing unrelated kernel object graphs.
    if (declaration && recordDepth) {
      if (btf_is_typedef(type))
        return debug.createTypedef(pointee(type->type,tags),types.image.name(id),file,0,file);
      if (btf_is_struct(type) || btf_is_union(type)) {
        // BTF forbids an unnamed FWD. Import an anonymous record's fields
        // with their exact layout so its enclosing typedef stays valid.
        if (types.image.name(id).empty()) return get(id);
        return debug.createForwardDecl(btf_is_struct(type) ? dwarf::DW_TAG_structure_type :
            dwarf::DW_TAG_union_type,types.image.name(id),file,file,0);
      }
    }
    return get(id);
  }
public:
  bool supported=true;
  DebugTypes(ImageTypes &t, DIBuilder &d, DIFile *f, bool forDeclaration=false) :
      types(t),debug(d),file(f),declaration(forDeclaration) {}
  DIType *get(unsigned id) {
    if (!id) return nullptr;
    auto *type=types.image.type(id);
    bool nested=declaration && recordDepth && btf_is_ptr(type);
    auto &cache=nested ? nestedPointers : imported;
    auto found=cache.find(id);
    if (found!=cache.end()) {
      std::set<unsigned> seen;
      if (!nested && !invalid.empty() && invalidGraph(id,seen))supported=false;
      return cast_or_null<DIType>(found->second.get());
    }
    // An outer argument may point back to its own record. Reuse that
    // in-progress pointer instead of treating the recursive edge as a new
    // nested pointer with the same image ID.
    if (nested && visiting.count(id) && imported.count(id))
      return cast_or_null<DIType>(imported[id].get());
    if (!visiting.insert(id).second) {fail();return nullptr;}
    DIType *result=nullptr;
    // Declaration tags may apply to records, members, typedefs or function
    // parameters. Do not silently erase them from an imported prototype.
    if (types.declarationTags.count(id)) fail();
    unsigned kind=btf_kind(type);auto name=types.image.name(id);
    if (kind==BTF_KIND_INT || kind==BTF_KIND_FLOAT)
      result=debug.createBasicType(name,type->size*8,kind==BTF_KIND_FLOAT ? dwarf::DW_ATE_float :
          btf_int_encoding(type)&BTF_INT_BOOL ? dwarf::DW_ATE_boolean :
          btf_int_encoding(type)&BTF_INT_CHAR ?
              (btf_int_encoding(type)&BTF_INT_SIGNED ? dwarf::DW_ATE_signed_char : dwarf::DW_ATE_unsigned_char) :
          btf_int_encoding(type)&BTF_INT_SIGNED ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned);
    else if (kind==BTF_KIND_PTR) {
      auto temporary=debug.createPointerType(nullptr,types.layout.getPointerSizeInBits(0))->clone();
      cache[id]=TrackingMDRef(temporary.get());
      SmallVector<Metadata *,4> tags;
      result=debug.createPointerType(pointee(type->type,tags),types.layout.getPointerSizeInBits(0),
          0,std::nullopt,"",debug.getOrCreateArray(tags));
      result=debug.replaceTemporary(std::move(temporary),cast<DIDerivedType>(result));
    } else if (kind==BTF_KIND_CONST || kind==BTF_KIND_VOLATILE || kind==BTF_KIND_RESTRICT) {
      unsigned tag=kind==BTF_KIND_CONST ? dwarf::DW_TAG_const_type :
          kind==BTF_KIND_VOLATILE ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
      auto temporary=debug.createQualifiedType(tag,nullptr)->clone();
      cache[id]=TrackingMDRef(temporary.get());
      result=debug.replaceTemporary(std::move(temporary),debug.createQualifiedType(tag,get(type->type)));
    } else if (kind==BTF_KIND_TYPEDEF) {
      auto temporary=debug.createTypedef(nullptr,name,file,0,file)->clone();
      cache[id]=TrackingMDRef(temporary.get());
      result=debug.replaceTemporary(std::move(temporary),debug.createTypedef(get(type->type),name,file,0,file));
    }
    else if (kind==BTF_KIND_STRUCT || kind==BTF_KIND_UNION) {
      auto *record=kind==BTF_KIND_STRUCT ? debug.createStructType(file,name,file,0,type->size*8,
          0,DINode::FlagZero,nullptr,debug.getOrCreateArray({})) :
          debug.createUnionType(file,name,file,0,type->size*8,0,DINode::FlagZero,debug.getOrCreateArray({}));
      // Native BTF may contain same-name, same-size records with different
      // members. Empty, uniqued DI records would merge before members are
      // filled, redirecting recursive edges into the other native record.
      record=MDNode::replaceWithDistinct(record->clone());
      cache[id]=TrackingMDRef(record);
      SmallVector<Metadata *,16> members;
      ++recordDepth;
      for (unsigned index=0; index<btf_vlen(type); ++index) {
        auto member=btf_members(type)[index];DIType *value=get(member.type);
        unsigned offset=btf_member_bit_offset(type,index),bits=btf_member_bitfield_size(type,index);
        int64_t size=btf__resolve_size(types.image.data,member.type);
        StringRef spelling=btf__name_by_offset(types.image.data,member.name_off);
        if (size<0) {fail();continue;}
        members.push_back(bits ? debug.createBitFieldMemberType(record,spelling,file,0,bits,offset,
            size ? offset/(size*8)*(size*8) : offset,DINode::FlagZero,value) :
            debug.createMemberType(record,spelling,file,0,size*8,0,offset,DINode::FlagZero,value));
      }
      --recordDepth;
      debug.replaceArrays(record,debug.getOrCreateArray(members));result=record;
    } else if (kind==BTF_KIND_ARRAY) {
      auto *array=btf_array(type);int64_t size=btf__resolve_size(types.image.data,id);
      result=debug.createArrayType(size<0 ? 0 : size*8,0,get(array->type),
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,array->nelems)}));
    } else if (kind==BTF_KIND_FWD)
      result=debug.createForwardDecl(btf_kflag(type) ? dwarf::DW_TAG_union_type : dwarf::DW_TAG_structure_type,
          name,file,file,0);
    else if (kind==BTF_KIND_FUNC_PROTO) {
      auto temporary=debug.createSubroutineType(debug.getOrCreateTypeArray({}))->clone();
      cache[id]=TrackingMDRef(temporary.get());
      SmallVector<Metadata *,8> signature{get(type->type)};
      for (unsigned i=0;i<btf_vlen(type);++i)signature.push_back(get(btf_params(type)[i].type));
      result=debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
      result=debug.replaceTemporary(std::move(temporary),cast<DISubroutineType>(result));
    } else if (kind==BTF_KIND_ENUM || kind==BTF_KIND_ENUM64) {
      SmallVector<Metadata *,8> values;
      for (unsigned i=0;i<btf_vlen(type);++i) {
        uint64_t number=kind==BTF_KIND_ENUM ?
            (btf_kflag(type) ? uint64_t(int64_t(btf_enum(type)[i].val)) : uint32_t(btf_enum(type)[i].val)) :
            uint64_t(btf_enum64(type)[i].val_lo32) | uint64_t(btf_enum64(type)[i].val_hi32)<<32;
        auto offset=kind==BTF_KIND_ENUM ? btf_enum(type)[i].name_off : btf_enum64(type)[i].name_off;
        values.push_back(debug.createEnumerator(btf__name_by_offset(types.image.data,offset),number,!btf_kflag(type)));
      }
      auto *underlying=debug.createBasicType("",type->size*8,btf_kflag(type) ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned);
      result=debug.createEnumerationType(file,name,file,0,type->size*8,0,debug.getOrCreateArray(values),underlying);
    } else fail();
    visiting.erase(id);cache[id]=TrackingMDRef(result);return result;
  }
};

static const btf_type *prototype(ImageTypes &types, Function &function) {
  auto *scope=function.getSubprogram();
  // Imports resolve by their actual ELF symbol, including compiler-generated
  // adapters whose debug scope can still name the original source function.
  StringRef name=scope && !function.isDeclaration() ? scope->getName() : function.getName();
  auto ids=types.image.find(BTF_KIND_FUNC,name);
  if (ids.size()!=1) return nullptr;
  auto *result=types.image.type(types.image.type(ids[0])->type);
  return result && btf_is_func_proto(result) ? result : nullptr;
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
#include "btf_storage_types.h"
static bool matches(ImageTypes &types, Function &function, const btf_type *proto) {
  if (!proto || function.isVarArg() || btf_vlen(proto)!=function.arg_size() ||
      !matches(types,function.getReturnType(),proto->type))return false;
  for (Argument &arg:function.args())
    if (!matches(types,arg.getType(),btf_params(proto)[arg.getArgNo()].type))return false;
  return true;
}
// Internal lowering can change the return ABI without changing arguments
// (for example, adding dispatch status). Keep the native parameter contract
// independently; an adapter's inherited debug scope does not identify its ABI.
static const btf_type *nativeDefinitionParameters(ImageTypes &types,Function &function) {
  auto *scope=function.getSubprogram();
  if (function.isDeclaration() || function.isVarArg() || !scope || !scope->getType() ||
      scope->getName()!=function.getName())return nullptr;
  auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
  if (ids.size()!=1 || types.functionSignatureTags.count(ids[0]))return nullptr;
  auto *proto=types.image.type(types.image.type(ids[0])->type);
  if (!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=function.arg_size())return nullptr;
  auto description=scope->getType()->getTypeArray();
  if (description.size()!=function.arg_size()+1)return nullptr;
  for (Argument &arg:function.args()) {
    unsigned id=btf_params(proto)[arg.getArgNo()].type;
    if (!matches(types,arg.getType(),id) || !types.describesParameter(id,
        dyn_cast_or_null<DIType>(description[arg.getArgNo()+1])))return nullptr;
  }
  return proto;
}
// Import declarations name the native function directly. If their generic IR
// fallback describes a native typed pointer as void*, recover the authoritative
// source prototype rather than emitting the erased pointee into object BTF.
// Definitions retain their source debug types, even after a source-level cast.
static bool erasedImportPointer(ImageTypes &types, Function &function,
                                const btf_type *proto) {
  auto *scope=function.getSubprogram();
  // This pass has already attached a matching-image declaration. Its nested
  // incomplete pointer types are intentional and need no second import.
  if (scope && scope->getFile() &&
      scope->getFile()->getFilename()=="matching-image-btf")return false;
  if (!scope || !scope->getType())return true;
  auto description=scope->getType()->getTypeArray();
  if (description.size()!=function.arg_size()+1)return true;
  auto erased=[&](unsigned id,DIType *source) {
    auto *native=types.image.type(types.image.strip(id));
    if (!native || !btf_is_ptr(native))return false;
    return !types.describes(id,source);
  };
  if (erased(proto->type,dyn_cast_or_null<DIType>(description[0])))return true;
  for (Argument &arg:function.args())
    if (erased(btf_params(proto)[arg.getArgNo()].type,
               dyn_cast_or_null<DIType>(description[arg.getArgNo()+1])))return true;
  return false;
}

// A source translation unit may only have a forward declaration for an
// argument record. The matching native FUNC identifies the complete outer
// record; leaving the forward type on a compiled definition makes the stock
// verifier unable to validate calls to that definition.
static bool incompleteDefinitionParameter(ImageTypes &types, unsigned id,
                                          DIType *source) {
  auto *pointer=types.image.type(types.image.strip(id));
  if (!pointer || !btf_is_ptr(pointer) ||
      !types.describesParameter(id,source))return false;
  auto *native=types.image.type(types.image.strip(pointer->type));
  if (!native || !(btf_is_struct(native) || btf_is_union(native)))return false;
  auto *derived=dyn_cast_or_null<DIDerivedType>(source);
  if (!derived || derived->getTag()!=dwarf::DW_TAG_pointer_type)return false;
  source=derived->getBaseType();
  while (auto *wrapper=dyn_cast_or_null<DIDerivedType>(source)) {
    unsigned tag=wrapper->getTag();
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    source=wrapper->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(source);
  return record && record->isForwardDecl() &&
      record->getName()==types.image.name(types.image.strip(pointer->type));
}

static unsigned callParameters(Module &module, ImageTypes &types, unsigned &unused);

// Completing a source prototype must also update its parameter variables.
// BTF declaration tags are attached to those nodes; leaving their old types
// disconnects the recovered signature from the global-call contract consumer.
static void replaceParameterDebugTypes(Function &function,ArrayRef<Metadata *> signature,
                                      DISubprogram *previousScope=nullptr) {
  auto *scope=function.getSubprogram();
  if (!previousScope)previousScope=scope;
  DenseMap<DILocalVariable *,DILocalVariable *> replacements;
  auto replace=[&](DILocalVariable *variable) -> DILocalVariable * {
    unsigned index=variable->getArg();
    if (variable->getScope()!=previousScope || !index || index>=signature.size())return variable;
    auto *type=dyn_cast_or_null<DIType>(signature[index]);
    if (!type || (variable->getType()==type && previousScope==scope))return variable;
    auto found=replacements.find(variable);
    if (found!=replacements.end())return found->second;
    auto *replacement=DILocalVariable::get(function.getContext(),scope,
        variable->getName(),variable->getFile(),variable->getLine(),type,index,
        variable->getFlags(),variable->getAlignInBits(),
        cast_or_null<MDTuple>(variable->getRawAnnotations()));
    replacements[variable]=replacement;return replacement;
  };
  SmallVector<Metadata *,8> retained;
  for (DINode *node:scope->getRetainedNodes()) {
    auto *variable=dyn_cast<DILocalVariable>(node);
    retained.push_back(variable ? replace(variable) : node);
  }
  for (Instruction &instruction:instructions(function))
    if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
      value->setVariable(replace(value->getVariable()));
  if (!replacements.empty())scope->replaceRetainedNodes(MDTuple::get(function.getContext(),retained));
}

// Decode exact finite PHI/select choices and boolean casts using LLVM values.
// Non-boolean cycles and unknown integer leaves remain unresolved.
static bool constantIndices(Value *value,std::set<int64_t> &choices,
    SmallPtrSet<Value *,16> &active,DenseMap<Value *,std::set<int64_t>> &done) {
  if(!value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64 ||
      isa<UndefValue>(value) || isa<PoisonValue>(value))return false;
  if(auto *constant=dyn_cast<ConstantInt>(value)) {
    choices.insert(constant->getSExtValue());return true;
  }
  auto cached=done.find(value);
  if(cached!=done.end()) {choices.insert(cached->second.begin(),cached->second.end());return true;}
  // i1 has precisely these two signed bit patterns. A zext maps true to 1;
  // a sext (or the GEP's implicit sign extension) maps it to -1.
  if(value->getType()->isIntegerTy(1)) {choices.insert(0);choices.insert(-1);return true;}
  if(!active.insert(value).second)return false;
  std::set<int64_t> result;
  if(auto *cast=dyn_cast<CastInst>(value)) {
    unsigned opcode=cast->getOpcode();
    if(opcode!=Instruction::ZExt && opcode!=Instruction::SExt && opcode!=Instruction::Trunc)return false;
    std::set<int64_t> inputs;
    if(!constantIndices(cast->getOperand(0),inputs,active,done))return false;
    unsigned from=cast->getOperand(0)->getType()->getIntegerBitWidth(),to=cast->getType()->getIntegerBitWidth();
    for(int64_t input:inputs) {
      APInt bits(from,input,true);
      result.insert((opcode==Instruction::SExt?bits.sextOrTrunc(to):bits.zextOrTrunc(to)).getSExtValue());
    }
  } else {
    SmallVector<Value *,8> inputs;
    if(auto *phi=dyn_cast<PHINode>(value))for(Value *input:phi->incoming_values())inputs.push_back(input);
    else if(auto *select=dyn_cast<SelectInst>(value))inputs={select->getTrueValue(),select->getFalseValue()};
    else return false;
    for(Value *input:inputs)if(!constantIndices(input,result,active,done))return false;
  }
  active.erase(value);done[value]=result;choices.insert(result.begin(),result.end());return true;
}
// A load may choose among distinct native field addresses. Only its loaded
// pointer type is a single fact; the variable address retains every offset.
template<typename Resolve>
static std::optional<Address> loadedPointer(ImageTypes &types,Value *address,Type *result,
                                            Resolve resolve,SmallPtrSet<Value *,16> seen={}) {
  if(!address || !types.addressValue(result))return std::nullopt;
  auto bytes=types.layout.getTypeStoreSize(result);
  if(bytes.isScalable())return std::nullopt;
  auto memberPointer=[&](Address location) -> std::optional<Address> {
    if(auto member=types.field(location.object,location.offset,bytes.getFixedValue()))
      return types.pointer(*member,result);
    return std::nullopt;
  };
  if(auto location=resolve(address))return memberPointer(*location);
  if(!seen.insert(address).second)return std::nullopt;
  if(auto *gep=dyn_cast<GEPOperator>(address)) {
    unsigned bits=types.layout.getIndexSizeInBits(gep->getPointerAddressSpace());
    if(bits>64)return std::nullopt;
    MapVector<Value *,APInt> variables;APInt constant(bits,0);
    if(!gep->collectOffset(types.layout,bits,variables,constant) || variables.size()!=1)return std::nullopt;
    auto base=resolve(gep->getPointerOperand());if(!base)return std::nullopt;
    std::set<int64_t> choices;SmallPtrSet<Value *,16> active;DenseMap<Value *,std::set<int64_t>> done;
    auto &variable=*variables.begin();
    if(!constantIndices(variable.first,choices,active,done) || choices.empty())return std::nullopt;
    std::optional<Address> fact;
    for(int64_t choice:choices) {
      bool overflow=false;
      APInt delta=APInt(bits,choice,true).smul_ov(variable.second,overflow);
      if(overflow)return std::nullopt;
      delta=delta.sadd_ov(constant,overflow);int64_t offset;
      if(overflow || __builtin_add_overflow(base->offset,delta.getSExtValue(),&offset))return std::nullopt;
      auto next=memberPointer({base->object,offset});
      if(!next || (fact && *fact!=*next))return std::nullopt;
      fact=next;
    }
    return fact;
  }
  SmallVector<Value *,8> inputs;
  if(auto *phi=dyn_cast<PHINode>(address))for(Value *input:phi->incoming_values())inputs.push_back(input);
  else if(auto *select=dyn_cast<SelectInst>(address))inputs={select->getTrueValue(),select->getFalseValue()};
  else return std::nullopt;
  std::optional<Address> fact;
  for(Value *input:inputs) {
    auto next=loadedPointer(types,input,result,resolve,seen);
    if(!next || (fact && *fact!=*next))return std::nullopt;
    fact=next;
  }
  return fact;
}

// Prove a loop-carried address type by induction, without publishing the
// hypothesis as a fact. A known incoming address anchors the proof; every
// other incoming path must reproduce its exact native type and offset.
static std::optional<Address> inductiveLoad(ImageTypes &types,Value *address,Type *result,
    PHINode &anchor,Address hypothesis,const DenseMap<Value *,Address> &facts,
    SmallPtrSet<Value *,16> seen);
static std::optional<Address> inductiveAddress(ImageTypes &types,Value *value,
    PHINode &anchor,Address hypothesis,const DenseMap<Value *,Address> &facts,
    SmallPtrSet<Value *,16> seen={}) {
  if(!value || !types.addressValue(value->getType()))return std::nullopt;
  if(value==&anchor)return hypothesis;
  if(auto known=constantAddress(types,value,facts))return known;
  if(!seen.insert(value).second)return std::nullopt;
  auto copy=[&](Value *input) {return inductiveAddress(types,input,anchor,hypothesis,facts,seen);};
  if(auto *load=dyn_cast<LoadInst>(value)) {
    if(load->isAtomic())return std::nullopt;
    return inductiveLoad(types,load->getPointerOperand(),load->getType(),anchor,hypothesis,facts,seen);
  }
  if(isa<PHINode>(value) || isa<SelectInst>(value)) {
    SmallVector<Value *,8> inputs;
    if(auto *phi=dyn_cast<PHINode>(value))for(Value *input:phi->incoming_values())inputs.push_back(input);
    else {auto *select=cast<SelectInst>(value);inputs={select->getTrueValue(),select->getFalseValue()};}
    std::optional<Address> result;
    for(Value *input:inputs) {
      if(isa<ConstantPointerNull>(input))continue;
      auto next=copy(input);
      if(!next || (result && *result!=*next))return std::nullopt;
      result=next;
    }
    return result;
  }
  auto *operation=dyn_cast<Operator>(value);if(!operation)return std::nullopt;
  if(auto *gep=dyn_cast<GEPOperator>(value)) {
    APInt bytes(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if(!gep->accumulateConstantOffset(types.layout,bytes) || !bytes.isSignedIntN(64))return std::nullopt;
    auto result=copy(gep->getPointerOperand());int64_t offset;
    if(result && !__builtin_add_overflow(result->offset,bytes.getSExtValue(),&offset)) {
      result->offset=offset;return result;
    }
  } else if(operation->getOpcode()==Instruction::PtrToInt ||
            operation->getOpcode()==Instruction::IntToPtr ||
            operation->getOpcode()==Instruction::BitCast) {
    return copy(operation->getOperand(0));
  } else if(operation->getOpcode()==Instruction::Add || operation->getOpcode()==Instruction::Sub) {
    auto *constant=dyn_cast<ConstantInt>(operation->getOperand(1));
    if(!constant || !constant->getValue().isSignedIntN(64))return std::nullopt;
    auto result=copy(operation->getOperand(0));int64_t offset;
    if(!result)return std::nullopt;
    bool overflow=operation->getOpcode()==Instruction::Add ?
        __builtin_add_overflow(result->offset,constant->getSExtValue(),&offset) :
        __builtin_sub_overflow(result->offset,constant->getSExtValue(),&offset);
    if(!overflow) {result->offset=offset;return result;}
  }
  return std::nullopt;
}
static std::optional<Address> inductiveLoad(ImageTypes &types,Value *address,Type *result,
    PHINode &anchor,Address hypothesis,const DenseMap<Value *,Address> &facts,
    SmallPtrSet<Value *,16> seen) {
  return loadedPointer(types,address,result,[&](Value *value) {
    return inductiveAddress(types,value,anchor,hypothesis,facts,seen);
  },seen);
}
static std::optional<Address> inductivePhi(ImageTypes &types,PHINode &phi,
                                          const DenseMap<Value *,Address> &facts) {
  std::optional<Address> anchor;
  for(Value *input:phi.incoming_values())if(auto known=constantAddress(types,input,facts)) {
    if(anchor && *anchor!=*known)return std::nullopt;
    anchor=known;
  }
  if(!anchor || !anchor->object || btf__resolve_size(types.image.data,anchor->object)<=0)return std::nullopt;
  for(Value *input:phi.incoming_values()) {
    if(isa<ConstantPointerNull>(input))continue;
    auto next=inductiveAddress(types,input,phi,*anchor,facts);
    if(!next || *next!=*anchor)return std::nullopt;
  }
  return anchor;
}

struct TypeRecovery : PassInfoMixin<TypeRecovery> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if (!path)report_fatal_error("ebpfos-btf-types requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    auto &context=module.getContext();DIBuilder debug(module,true);
    auto *file=debug.createFile("matching-image-btf",".");
    DebugTypes imported(types,debug,file), declarations(types,debug,file,true);
    DICompileUnit *unit=nullptr;unsigned recovered=0,imports=0,globals=0,values=0,fields=0,containers=0,integerPointers=0,koperationReturns=0,variableResults=0;
    bool changed=false;unsigned loopPointers=0;
    auto number=[&](int64_t value) {return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),value));};
    DenseMap<GlobalVariable *,Address> globalFacts;
    unsigned storageRoots=nativeStorageRoots(module,types,globalFacts);
    DenseMap<DIGlobalVariableExpression *,DIGlobalVariableExpression *> replacements;
    // Section/runtime-pointer lowering can introduce a native pointer-valued
    // variable with a void* debug fallback. The actual extern symbol, unique
    // image VAR and pointer storage ABI identify its type, not its spelling.
    for (GlobalVariable &global:module.globals()) {
      if (!global.isDeclaration() || !global.hasExternalLinkage() ||
          global.getSection()!=".ksyms" || global.getAddressSpace()!=0)continue;
      auto ids=types.image.find(BTF_KIND_VAR,global.getName());
      if (ids.size()!=1 || types.declarationTags.count(ids[0]))continue;
      unsigned id=types.image.type(ids[0])->type;
      auto *native=types.image.type(types.image.strip(id));
      if (!native || !btf_is_ptr(native) || !matches(types,global.getValueType(),id))continue;
      globalFacts[&global]={id,0};
      SmallVector<DIGlobalVariableExpression *,2> descriptions;
      global.getDebugInfo(descriptions);
      bool precise=!descriptions.empty();
      for (auto *expression:descriptions) {
        auto *variable=expression->getVariable();
        DIType *source=variable->getType();
        // A recovered declaration may intentionally stop at pointers stored
        // in its complete outer record. Recognize that imported graph only
        // after checking it against this exact VAR again.
        while (auto *wrapper=dyn_cast_or_null<DIDerivedType>(source))
          source=wrapper->getBaseType();
        auto *record=dyn_cast_or_null<DICompositeType>(source);
        bool importedRecord=record && !record->isForwardDecl() && record->getFile() &&
            record->getFile()->getFilename()=="matching-image-btf";
        precise &= types.describes(id,variable->getType()) ||
            (importedRecord && types.describesParameter(id,variable->getType()));
      }
      if (precise)continue;
      imported.supported=true;
      DIType *type=imported.get(id);
      if (!imported.supported) {
        declarations.supported=true;
        type=declarations.get(id);
        if (!declarations.supported)continue;
      }
      if (!type)continue;
      if (descriptions.empty()) {
        if (!unit)unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS matching BTF",true,"",0);
        global.addDebugInfo(debug.createGlobalVariableExpression(unit,global.getName(),
            global.getName(),file,0,type,false,false));
      } else {
        global.eraseMetadata(LLVMContext::MD_dbg);
        for (auto *expression:descriptions) {
          auto *variable=expression->getVariable();
          // A cut can retain an extern's source scope without listing its
          // CU as a module root. Once the recovered type makes that scope
          // reachable, the backend rejects the dangling CU and drops BTF.
          // Preserve the real source scope and retain its existing CU.
          DIScope *scope=variable->getScope();
          while (scope && !isa<DICompileUnit>(scope))scope=scope->getScope();
          if (auto *cu=dyn_cast_or_null<DICompileUnit>(scope)) {
            auto *units=module.getOrInsertNamedMetadata("llvm.dbg.cu");
            bool listed=false;
            for (auto *existing:units->operands())listed |= existing==cu;
            if (!listed)units->addOperand(cu);
          }
          // Keep source scopes, locations, alignment and declaration tags.
          // Only the extern's lost type changes; executable storage does not.
          auto *replacement=debug.createGlobalVariableExpression(variable->getScope(),
              variable->getName(),global.getName(),variable->getFile(),variable->getLine(),
              type,false,false,expression->getExpression(),variable->getStaticDataMemberDeclaration(),
              variable->getTemplateParams(),variable->getAlignInBits(),variable->getAnnotations());
          replacements[expression]=replacement;
          global.addDebugInfo(replacement);
        }
      }
      ++globals;changed=true;
    }
    if (auto *units=module.getNamedMetadata("llvm.dbg.cu"))
      for (auto *operand:units->operands())if (auto *cu=dyn_cast<DICompileUnit>(operand)) {
        SmallVector<Metadata *,16> retained;bool replaced=false;
        for (auto *expression:cu->getGlobalVariables()) {
          auto found=replacements.find(expression);
          retained.push_back(found==replacements.end() ? expression : found->second);
          replaced |= found!=replacements.end();
        }
        if (replaced)cu->replaceGlobalVariables(DIGlobalVariableExpressionArray(debug.getOrCreateArray(retained)));
      }
    for (Function &function:module) {
      if (function.isIntrinsic())continue;
      auto *proto=prototype(types,function);
      bool exact=matches(types,function,proto);
      auto *source=function.getSubprogram();
      bool incomplete=false;
      if (exact && source && !function.isDeclaration() && source->getType()) {
        auto description=source->getType()->getTypeArray();
        if (description.size()==function.arg_size()+1)
          for (Argument &arg:function.args())
            incomplete |= incompleteDefinitionParameter(types,
                btf_params(proto)[arg.getArgNo()].type,
                dyn_cast_or_null<DIType>(description[arg.getArgNo()+1]));
      }
      // Repair erased native declarations and incomplete outer records of
      // definitions from the matching FUNC, keeping body debug scopes intact.
      if (exact && (!function.getSubprogram() ||
          incomplete ||
          (function.isDeclaration() && erasedImportPointer(types,function,proto)))) {
        imported.supported=true;
        SmallVector<Metadata *,8> signature{imported.get(proto->type)};
        for (Argument &arg:function.args())signature.push_back(imported.get(btf_params(proto)[arg.getArgNo()].type));
        DebugTypes *target=&imported;
        // Retain complete native types whenever they import cleanly. Only a
        // declaration whose unrelated nested graph cannot be represented
        // needs incomplete types behind its record members' pointers.
        if ((function.isDeclaration() || incomplete) && !imported.supported) {
          target=&declarations;
          target->supported=true;
          signature.clear();
          signature.push_back(target->get(proto->type));
          for (Argument &arg:function.args())
            signature.push_back(target->get(btf_params(proto)[arg.getArgNo()].type));
        }
        auto functionIds=types.image.find(BTF_KIND_FUNC,function.getName());
        bool declTags=functionIds.size()==1 && types.functionSignatureTags.count(functionIds[0]);
        if (target->supported && !declTags) {
          auto *signatureType=debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
          // A real source declaration can carry argument/function annotations.
          // Retain its scope while replacing erased types, just as for a
          // definition. Inherited adapter scopes belong to another symbol.
          bool sourceDeclaration=function.isDeclaration() && source &&
              source->getName()==function.getName() &&
              (source->getLinkageName().empty() || source->getLinkageName()==function.getName());
          if (incomplete || sourceDeclaration) {
            auto *previousScope=source;
            if (sourceDeclaration) {
              // LLVM requires declarations to use uniqued nodes. Build
              // a new node rather than mutating the shared source node.
              source=DISubprogram::get(context,source->getScope(),source->getName(),
                  source->getLinkageName(),source->getFile(),source->getLine(),
                  signatureType,source->getScopeLine(),source->getContainingType(),
                  source->getVirtualIndex(),source->getThisAdjustment(),source->getFlags(),
                  source->getSPFlags(),source->getUnit(),source->getTemplateParams(),
                  source->getDeclaration(),source->getRetainedNodes(),source->getThrownTypes(),
                  source->getAnnotations(),source->getTargetFuncName());
              function.setSubprogram(source);
            } else source->replaceType(signatureType);
            replaceParameterDebugTypes(function,signature,previousScope);
            if (function.isDeclaration())++imports;else ++recovered;
            changed=true;
          } else {
            if (!unit)unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS matching BTF",true,"",0);
            auto flags=DISubprogram::SPFlagOptimized;
            if (!function.isDeclaration())flags |= DISubprogram::SPFlagDefinition;
            if (function.hasLocalLinkage())flags |= DISubprogram::SPFlagLocalToUnit;
            auto *scope=debug.createFunction(file,function.getName(),function.getName(),file,0,
                signatureType,0,DINode::FlagPrototyped,flags);
            if (!function.isDeclaration())scope->replaceUnit(unit);
            function.setSubprogram(scope);
            if (!function.isDeclaration())for (Argument &arg:function.args()) {
              StringRef name=btf__name_by_offset(types.image.data,btf_params(proto)[arg.getArgNo()].name_off);
              auto *variable=debug.createParameterVariable(scope,name.empty() ? "arg"+std::to_string(arg.getArgNo()) : name.str(),arg.getArgNo()+1,
                  file,0,cast<DIType>(signature[arg.getArgNo()+1]),true);
              debug.insertDbgValueIntrinsic(&arg,variable,debug.createExpression(),DILocation::get(context,0,0,scope),
                  &*function.getEntryBlock().getFirstInsertionPt());
            }
            for (Instruction &instruction:instructions(function))
              if (!instruction.getDebugLoc())instruction.setDebugLoc(DebugLoc(DILocation::get(context,0,0,scope)));
            if (function.isDeclaration())++imports;else ++recovered;
            changed=true;
          }
        }
      }
      if (function.isDeclaration())continue;
      DenseMap<Value *,Address> facts;DenseMap<Value *,Address> expected;
      for (auto &global:globalFacts)facts[global.first]=global.second;
      for (Instruction &instruction:instructions(function))
        if (auto fact=koperationResult(types,instruction)) {
          facts[&instruction]=*fact;++koperationReturns;
        } else if (auto fact=nativeVariableResult(types,instruction)) {
          facts[&instruction]=*fact;++variableResults;
        } else if (auto fact=nativePerCpuStorage(types,instruction,facts)) {
          facts[&instruction]=*fact;
        }
      DenseMap<Value *,Address> descriptions;
      SmallPtrSet<Value *,16> ambiguous;
      auto describe=[&](Value *value,Address fact) {
        auto found=descriptions.find(value);
        if (found!=descriptions.end() && found->second!=fact)ambiguous.insert(value);
        else descriptions.try_emplace(value,fact);
      };
      if (auto *parameters=nativeDefinitionParameters(types,function)) {
        for (Argument &arg:function.args())if (auto fact=types.pointer(btf_params(parameters)[arg.getArgNo()].type,arg.getType()))facts[&arg]=*fact;
      } else if (exact) {
        for (Argument &arg:function.args())if (auto fact=types.pointer(btf_params(proto)[arg.getArgNo()].type,arg.getType()))facts[&arg]=*fact;
      }
      if (exact) {
        for (BasicBlock &block:function)if (auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
          if (ret->getReturnValue())if (auto fact=types.pointer(proto->type,ret->getReturnValue()->getType()))expected[ret->getReturnValue()]=*fact;
      }
      for (Instruction &instruction:instructions(function)) {
        if (auto *value=dyn_cast<DbgValueInst>(&instruction)) {
          if (value->getExpression()->getNumElements() || value->getNumVariableLocationOps()!=1)continue;
          auto *location=value->getValue();if (!location)continue;
          if (auto fact=types.pointer(types.fromDebug(value->getVariable()->getType()),location->getType())) {
            // A void* alias describes no pointee. Seeding it on a load or
            // call would block the stronger field/return fact below, and it
            // must not make a typed description of the same value ambiguous.
            if (!fact->object)continue;
            if (isa<Argument>(location)) {
              if (value->getVariable()->getScope()==function.getSubprogram() && value->getVariable()->getArg())
                describe(location,*fact);
            } else describe(location,*fact);
          }
        } else if (auto *decl=dyn_cast<DbgDeclareInst>(&instruction)) {
          if (decl->getExpression()->getNumElements())continue;
          unsigned id=types.fromDebug(decl->getVariable()->getType());
          if (id && isa_and_nonnull<AllocaInst>(decl->getAddress()))describe(decl->getAddress(),Address{id,0});
        }
      }
      for (auto &description:descriptions) {
        if (ambiguous.count(description.first))continue;
        auto *value=description.first;
        if (isa<Argument>(value) || isa<AllocaInst>(value) || isa<LoadInst>(value) || isa<CallInst>(value))
          facts.try_emplace(value,description.second);
        else expected.try_emplace(value,description.second);
      }
      // Recompute derived facts until stable. Only exact homogeneous joins,
      // full pointer-width conversions and constant address offsets qualify.
      bool progress=true;SmallPtrSet<Instruction *,16> containerValues;
      while (progress) {
        progress=false;
        for (Instruction &instruction:instructions(function)) {
          if (!types.addressValue(instruction.getType()) || facts.count(&instruction))continue;
          std::optional<Address> fact;
          auto copy=[&](Value *value) {fact=constantAddress(types,value,facts);};
          if (auto *gep=dyn_cast<GetElementPtrInst>(&instruction)) {
            APInt offset(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
            if (gep->accumulateConstantOffset(types.layout,offset) && offset.isSignedIntN(64)) {
              copy(gep->getPointerOperand());
              if (fact) {int64_t next;if (__builtin_add_overflow(fact->offset,offset.getSExtValue(),&next))fact.reset();else fact->offset=next;}
            }
          } else if (auto *conversion=dyn_cast<CastInst>(&instruction)) {
            if ((isa<PtrToIntInst>(conversion) || isa<IntToPtrInst>(conversion) || isa<BitCastInst>(conversion)) &&
                types.addressValue(conversion->getOperand(0)->getType()))copy(conversion->getOperand(0));
          } else if (auto *binary=dyn_cast<BinaryOperator>(&instruction)) {
            auto *constant=dyn_cast<ConstantInt>(binary->getOperand(1));
            if (constant && constant->getValue().isSignedIntN(64) &&
                (binary->getOpcode()==Instruction::Add || binary->getOpcode()==Instruction::Sub)) {
              copy(binary->getOperand(0));
              if (fact) {int64_t next;bool overflow=binary->getOpcode()==Instruction::Add ?
                  __builtin_add_overflow(fact->offset,constant->getSExtValue(),&next) :
                  __builtin_sub_overflow(fact->offset,constant->getSExtValue(),&next);
                if (overflow)fact.reset();else fact->offset=next;}
            }
          } else if (auto *load=dyn_cast<LoadInst>(&instruction)) {
            fact=loadedPointer(types,load->getPointerOperand(),load->getType(),
                [&](Value *value) {return constantAddress(types,value,facts);});
          } else if (auto *call=dyn_cast<CallInst>(&instruction)) {
            if (auto *callee=call->getCalledFunction())if (auto *calleeProto=prototype(types,*callee))
              if (matches(types,*callee,calleeProto))fact=types.pointer(calleeProto->type,call->getType());
          } else if (isa<PHINode>(instruction) || isa<SelectInst>(instruction)) {
            SmallVector<Value *,8> inputs;
            if (auto *phi=dyn_cast<PHINode>(&instruction))for (Value *value:phi->incoming_values())inputs.push_back(value);
            else {auto *select=cast<SelectInst>(&instruction);inputs={select->getTrueValue(),select->getFalseValue()};}
            bool complete=true;
            for (Value *value:inputs) {
              if (value==&instruction || isa<ConstantPointerNull>(value))continue;
              auto found=facts.find(value);
              if (found==facts.end() || (fact && *fact!=found->second)) {complete=false;break;}
              fact=found->second;
            }
            if (!complete) {
              fact.reset();
              if(auto *phi=dyn_cast<PHINode>(&instruction)) {
                fact=inductivePhi(types,*phi,facts);
                if(fact)++loopPointers;
              }
            }
          }
          if (!fact)continue;
          auto destination=expected.find(&instruction);
          if (destination!=expected.end() && fact->offset<0 && fact->offset!=INT64_MIN) {
            auto child=types.field(destination->second.object,-fact->offset,0);
            if (child && types.image.strip(*child)==types.image.strip(fact->object)) {
              fact=destination->second;containerValues.insert(&instruction);
            }
          }
          facts[&instruction]=*fact;progress=true;
        }
      }
      for (Argument &arg:function.args()) {
        auto found=facts.find(&arg);
        if (found==facts.end()) {
          if (function.getAttributes().hasParamAttr(arg.getArgNo(),"ebpfos.btf.pointee")) {
            function.removeParamAttr(arg.getArgNo(),"ebpfos.btf.pointee");changed=true;
          }
          continue;
        }
        auto attr=Attribute::get(context,"ebpfos.btf.pointee",std::to_string(found->second.object));
        if (function.getAttributes().getParamAttr(arg.getArgNo(),"ebpfos.btf.pointee")!=attr) {arg.addAttr(attr);changed=true;}
      }
      for (Instruction &instruction:instructions(function)) {
        // Recompute pass-owned descriptions; facts from a previous run must
        // not survive when their inputs or the matching BTF have changed.
        for (const char *key:{"ebpfos.btf.pointee","ebpfos.btf.access","ebpfos.btf.container"})
          if (instruction.getMetadata(key)) {instruction.setMetadata(key,nullptr);changed=true;}
        auto found=facts.find(&instruction);
        if (found!=facts.end()) {
          auto *description=MDNode::get(context,{number(found->second.object),number(found->second.offset)});
          if (instruction.getMetadata("ebpfos.btf.pointee")!=description) {
            instruction.setMetadata("ebpfos.btf.pointee",description);changed=true;
          }
          ++values;integerPointers+=instruction.getType()->isIntegerTy();
        }
        Value *address=nullptr;Type *value=nullptr;
        if (auto *load=dyn_cast<LoadInst>(&instruction)) {address=load->getPointerOperand();value=load->getType();}
        if (auto *store=dyn_cast<StoreInst>(&instruction)) {address=store->getPointerOperand();value=store->getValueOperand()->getType();}
        auto origin=constantAddress(types,address,facts);
        if (origin)if (auto member=types.field(origin->object,origin->offset,
            types.layout.getTypeStoreSize(value).getFixedValue())) {
          auto *description=MDNode::get(context,{number(origin->object),number(origin->offset),number(*member)});
          if (instruction.getMetadata("ebpfos.btf.access")!=description) {
            instruction.setMetadata("ebpfos.btf.access",description);changed=true;
          }
          ++fields;
        }
        if (containerValues.count(&instruction)) {
          auto *description=MDNode::get(context,{MDString::get(context,"enclosing-allocation-required")});
          if (instruction.getMetadata("ebpfos.btf.container")!=description) {
            instruction.setMetadata("ebpfos.btf.container",description);changed=true;
          }
          ++containers;
        }
      }
    }
    unsigned unused=0,callTypes=callParameters(module,types,unused);
    changed |= callTypes!=0 || unused!=0;
    debug.finalize();
    if ((recovered || imports || globals) && !module.getModuleFlag("Debug Info Version"))
      module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    if (verifyModule(module,&errs()))report_fatal_error("BTF recovery produced invalid LLVM debug information");
    outs()<<json::Value(json::Object{{"prototypes",recovered},{"import_prototypes",imports},{"global_import_types",globals},{"global_storage_roots",storageRoots},{"pointer_values",values},
        {"integer_pointer_values",integerPointers},{"loop_pointer_values",loopPointers},
        {"field_accesses",fields},{"container_relations",containers},
        {"call_parameters",callTypes},{"unused_pointer_operands",unused},{"koperation_pointer_results",koperationReturns},
        {"native_variable_pointer_results",variableResults}})<<'\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

// A native struct pointer crossing a global BPF call is not a byte buffer.
// Without an argument contract, stock BPF converts its BTF signature into
// PTR_TO_MEM and checks a whole-record access at the caller. Use the stock
// untrusted struct-pointer contract: it preserves native type identity, gives
// no trust or write permission, and the verifier still checks every caller.
// Apply this to native-ABI exports and matching original global definitions
// in their admission module, not arbitrary pointers from value analysis.
static bool observesArgument(Argument &argument) {
    SmallVector<Argument *,8> pending{&argument};
    SmallPtrSet<Argument *,32> seen;
    while (!pending.empty()) {
      Argument *next=pending.pop_back_val();
      if (!seen.insert(next).second)continue;
      if (next->hasNonNullAttr() || next->getDereferenceableBytes() ||
          next->hasByValAttr() || next->hasInAllocaAttr() ||
          next->hasPreallocatedAttr())return true;
      if (auto *scope=next->getParent()->getSubprogram())
        for (DINode *node:scope->getRetainedNodes()) {
          auto *variable=dyn_cast<DILocalVariable>(node);
          if (!variable || variable->getArg()!=next->getArgNo()+1)continue;
          if (auto *array=dyn_cast_or_null<MDNode>(variable->getRawAnnotations()))
            for (const MDOperand &operand:array->operands()) {
              auto *tag=dyn_cast_or_null<MDNode>(operand.get());
              if (!tag || tag->getNumOperands()!=2)continue;
              auto *kind=dyn_cast<MDString>(tag->getOperand(0));
              auto *value=dyn_cast<MDString>(tag->getOperand(1));
              if (kind && value && kind->getString()=="btf_decl_tag" &&
                  value->getString().starts_with("arg:"))return true;
            }
        }
      for (Use &use:next->uses()) {
        if (isa<DbgVariableIntrinsic>(use.getUser()))continue;
        auto *call=dyn_cast<CallBase>(use.getUser());
        if (!call || !call->isArgOperand(&use))return true;
        auto *callee=call->getCalledFunction();
        unsigned index=call->getArgOperandNo(&use);
        // A by-value call reads the argument before entering its callee.
        // Declarations, indirect calls and all non-forwarding uses also
        // need their ordinary pointer contract.
        if (!callee || callee->isDeclaration() || index>=callee->arg_size() ||
            call->paramHasAttr(index,Attribute::NonNull) ||
            call->paramHasAttr(index,Attribute::Dereferenceable) ||
            call->paramHasAttr(index,Attribute::ByVal) ||
            callee->getArg(index)->hasByValAttr())return true;
        pending.push_back(callee->getArg(index));
      }
    }
    return false;
}

static unsigned callParameters(Module &module, ImageTypes &types, unsigned &unused) {
    auto &context=module.getContext();unsigned tagged=0;
    bool admissionModule=false;
    for (Function &root:module)
      if (auto *contract=root.getMetadata("ebpfos.route.admission"))
        admissionModule |= contract->getNumOperands()>=9 &&
            root.getSection().starts_with("fentry/");
    if (!admissionModule)return 0;
    auto uniqueRecord=[&](unsigned id) {
      std::string name=types.image.name(id);
      auto essential=[](StringRef name) {return name.split("___").first;};
      unsigned candidates=0;
      for (unsigned next=1;next<btf__type_cnt(types.image.data);++next)
        if (btf_is_struct(types.image.type(next)) &&
            essential(types.image.name(next))==essential(name))++candidates;
      return candidates==1;
    };
    for (Function &function:module) {
      auto *contract=function.getMetadata("ebpfos.route.entry");
      auto *scope=function.getSubprogram();
      if (function.isDeclaration() || function.hasLocalLinkage() || !scope ||
          !scope->getType())continue;
      StringRef name=function.getName();
      if (contract) {
        if (contract->getNumOperands()<9)continue;
        bool admission=false;
        for (Function &root:module)
          admission |= root.getMetadata("ebpfos.route.admission")==contract &&
              root.getSection().starts_with("fentry/");
        auto *source=dyn_cast<MDString>(contract->getOperand(8));
        if (!admission || !source)continue;
        name=source->getString();
      } else if (scope->getName()!=name) {
        // Compiler adapters are not the native function named by their
        // inherited debug scope. Original definitions match their ELF name.
        continue;
      }
      auto ids=types.image.find(BTF_KIND_FUNC,name);
      if (ids.size()!=1 || types.functionSignatureTags.count(ids.front()))continue;
      auto *proto=types.image.type(types.image.type(ids.front())->type);
      if (!proto || !btf_is_func_proto(proto) || !matches(types,function,proto))continue;
      auto signature=scope->getType()->getTypeArray();
      if (signature.size()!=function.arg_size()+1)continue;
      SmallVector<Metadata *,8> retained;
      DenseMap<DILocalVariable *,DILocalVariable *> replacements;
      for (DINode *node:scope->getRetainedNodes()) {
        auto *variable=dyn_cast<DILocalVariable>(node);
        unsigned index=variable ? variable->getArg() : 0;
        if (!index || index>function.arg_size() || variable->getScope()!=scope) {
          retained.push_back(node);continue;
        }
        unsigned id=btf_params(proto)[index-1].type;
        auto *pointer=types.image.type(types.image.strip(id));
        auto *source=dyn_cast_or_null<DIType>(signature[index]);
        auto *record=pointer && btf_is_ptr(pointer) ?
            types.image.type(types.image.strip(pointer->type)) : nullptr;
        if (!record || !btf_is_struct(record) || !record->size ||
            types.image.name(types.image.strip(pointer->type)).empty() ||
            variable->getType()!=source ||
            (!contract && !uniqueRecord(types.image.strip(pointer->type)))) {
          retained.push_back(node);continue;
        }
        if (!types.describes(id,source)) {
          auto *outer=source;
          while (auto *derived=dyn_cast_or_null<DIDerivedType>(outer))
            outer=derived->getBaseType();
          auto *description=dyn_cast_or_null<DICompositeType>(outer);
          // A missing outer layout or ambiguous native record name is not a
          // recoverable call contract. Do not change existing exact matches.
          if (!description || description->isForwardDecl() ||
              !uniqueRecord(types.image.strip(pointer->type)) ||
              !types.describesParameter(id,source)) {
            retained.push_back(node);continue;
          }
        }
        SmallVector<Metadata *,4> annotations;
        bool existing=false;
        if (auto *array=dyn_cast_or_null<MDNode>(variable->getRawAnnotations()))
          for (const MDOperand &operand:array->operands()) {
            annotations.push_back(operand.get());
            auto *annotation=dyn_cast_or_null<MDNode>(operand.get());
            if (!annotation || annotation->getNumOperands()!=2)continue;
            auto *kind=dyn_cast<MDString>(annotation->getOperand(0));
            auto *value=dyn_cast<MDString>(annotation->getOperand(1));
            existing |= kind && value && kind->getString()=="btf_decl_tag" &&
                value->getString().starts_with("arg:");
          }
        if (existing) {retained.push_back(node);continue;}
        // Stock arg:untrusted excludes NULL. An unused pointer needs no
        // record access contract. Keep the published native signature, but
        // canonicalize direct compiled-call operands to NULL so stock's
        // generic memory-argument check need not read the unused record.
        // Source contracts and all observable uses remain unchanged.
        if (!observesArgument(*function.getArg(index-1))) {
          for (User *user:function.users()) {
            auto *call=dyn_cast<CallBase>(user);
            if (!call || call->getCalledFunction()!=&function)continue;
            unsigned argument=index-1;
            if (call->paramHasAttr(argument,Attribute::NonNull) ||
                call->paramHasAttr(argument,Attribute::Dereferenceable) ||
                call->paramHasAttr(argument,Attribute::ByVal))continue;
            auto *value=ConstantPointerNull::get(cast<PointerType>(function.getArg(argument)->getType()));
            if (call->getArgOperand(argument)!=value) {
              call->setArgOperand(argument,value);++unused;
            }
          }
          retained.push_back(node);continue;
        }
        annotations.push_back(MDTuple::get(context,{
          MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:untrusted")}));
        auto *replacement=DILocalVariable::get(context,scope,variable->getName(),
            variable->getFile(),variable->getLine(),source,index,variable->getFlags(),
            variable->getAlignInBits(),MDTuple::get(context,annotations));
        retained.push_back(replacement);replacements[variable]=replacement;++tagged;
      }
      if (replacements.empty())continue;
      scope->replaceRetainedNodes(MDTuple::get(context,retained));
      for (Instruction &instruction:instructions(function))
        if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction)) {
          auto found=replacements.find(value->getVariable());
          if (found!=replacements.end())value->setVariable(found->second);
        }
    }
    return tagged;
}
struct CallTypes : PassInfoMixin<CallTypes> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if (!path)report_fatal_error("ebpfos-btf-call-types requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    unsigned unused=0,tagged=callParameters(module,types,unused);
    if (verifyModule(module,&errs()))report_fatal_error("invalid BTF call argument descriptions");
    outs()<<json::Value(json::Object{{"call_parameters",tagged},{"unused_pointer_operands",unused}})<<'\n';
    return tagged || unused ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-btf-types",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if (name=="ebpfos-btf-types")passes.addPass(TypeRecovery());
        else if (name=="ebpfos-btf-call-types")passes.addPass(CallTypes());
        else return false;
        return true;
      });}};
}
