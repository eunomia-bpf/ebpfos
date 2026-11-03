// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "llvm/IR/DIBuilder.h"
namespace ebpfos {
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
  bool activeRecord(unsigned id) const {
    std::set<unsigned> seen;
    while(id && seen.insert(id).second) {
      auto *type=types.image.type(id);
      if(!type)return false;
      if(btf_is_typedef(type) || btf_is_const(type) || btf_is_volatile(type) ||
         btf_is_restrict(type) || btf_is_type_tag(type)) {id=type->type;continue;}
      return (btf_is_struct(type) || btf_is_union(type)) &&
        visiting.count(id) && imported.count(id);
    }
    return false;
  }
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
        // A backedge is to this exact in-progress image record, not an
        // unrelated opaque pointee. Preserve the recursive identity even
        // when another declaration encountered its pointer first.
        if (activeRecord(id)) return get(id);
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
    if(nested && activeRecord(type->type)) {
      if(types.declarationTags.count(id))fail();
      SmallVector<Metadata *,4> tags;
      return debug.createPointerType(pointee(type->type,tags),types.layout.getPointerSizeInBits(0),
          0,std::nullopt,"",debug.getOrCreateArray(tags));
    }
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
    unsigned alignment=types.abiAlignment(id);
    if(alignment==~0u || alignment>~0u/8) {fail();alignment=0;}
    SmallVector<Metadata *,2> abiTags;
    if(auto found=types.image.storageDeclTags.find(id);found!=types.image.storageDeclTags.end())
      for(auto [flag,index,text]:found->second)
        if(!flag && index==-1 && cell_abi_alignment_tag(text.c_str()) &&
            cell_abi_alignment_tag(text.c_str())!=~0u)
          abiTags.push_back(MDTuple::get(file->getContext(),{
              MDString::get(file->getContext(),"btf_decl_tag"),
              MDString::get(file->getContext(),text)}));
    auto annotations=debug.getOrCreateArray(abiTags);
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
      result=debug.replaceTemporary(std::move(temporary),debug.createTypedef(get(type->type),name,file,0,file,alignment*8,DINode::FlagZero,annotations));
    }
    else if (kind==BTF_KIND_STRUCT || kind==BTF_KIND_UNION) {
      // Distinct records preserve source identity before recursive members
      // are filled. Retain ABI annotations in LLVM's ordinary BTF producer.
      auto *record=DICompositeType::getDistinct(file->getContext(),
          kind==BTF_KIND_STRUCT ? dwarf::DW_TAG_structure_type : dwarf::DW_TAG_union_type,
          name,file,0,file,nullptr,type->size*8,alignment*8,0,DINode::FlagZero,
          debug.getOrCreateArray({}),0,nullptr,nullptr,"",nullptr,nullptr,nullptr,nullptr,nullptr,annotations);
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
      // DWARF permits an unnamed base type, but pahole then emits an invalid
      // anonymous BTF INT. Enum identity still belongs to the enumeration;
      // give its integer representation an ordinary C spelling and width.
      const char *signedName=type->size==1 ? "signed char" : type->size==2 ? "short" :
        type->size==4 ? "int" : "long long";
      const char *unsignedName=type->size==1 ? "unsigned char" : type->size==2 ? "unsigned short" :
        type->size==4 ? "unsigned int" : "unsigned long long";
      auto *underlying=debug.createBasicType(btf_kflag(type) ? signedName : unsignedName,
        type->size*8,btf_kflag(type) ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned);
      result=debug.createEnumerationType(file,name,file,0,type->size*8,0,debug.getOrCreateArray(values),underlying);
    } else fail();
    visiting.erase(id);cache[id]=TrackingMDRef(result);return result;
  }
};

} // namespace ebpfos
