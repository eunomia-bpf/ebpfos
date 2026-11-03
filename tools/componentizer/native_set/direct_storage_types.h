// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Support/SaveAndRestore.h"
#include <elfutils/libdw.h>
#include <dwarf.h>
#include <cstdint>
#include <optional>
#include <tuple>

namespace ebpfos::native_set {
// Recover omitted direct-location descriptions through the existing native
// type graph. This creates no type or allocation. Unsupported DWARF forms,
// annotations and ambiguous nominal records retain their refusal.
class DirectStorageTypes {
  BTF &image;
  std::map<std::tuple<uintptr_t,unsigned,bool,bool>,bool> matched;
  std::vector<std::pair<Dwarf_Die,unsigned>> records;
  struct Comparison { Dwarf_Die die; unsigned id; bool anchored,pointerTarget; };
  std::vector<Comparison> pending;
  bool checking=false,scalarProjection=false;
  static bool number(Dwarf_Die die,unsigned attr,Dwarf_Word &value) {
    Dwarf_Attribute record;
    return dwarf_attr(&die,attr,&record) && !dwarf_formudata(&record,&value);
  }
  static std::optional<Dwarf_Die> referenced(Dwarf_Die die) {
    Dwarf_Attribute record;Dwarf_Die target;
    if(!dwarf_attr(&die,DW_AT_type,&record) || !dwarf_formref_die(&record,&target))return {};
    return target;
  }
  bool enumeration(Dwarf_Die die,unsigned id) {
    auto *type=image.type(id);Dwarf_Word bytes=0,encoding=0;
    if((!btf_is_enum(type) && !btf_is_enum64(type)) ||
        !number(die,DW_AT_byte_size,bytes) || !bytes || bytes>8 ||
        type->size!=bytes || (!btf_is_enum64(type) && bytes>4))return false;
    Dwarf_Attribute attr;
    if(dwarf_attr(&die,DW_AT_declaration,&attr))return false;
    // DWARF may describe the enum's integer representation directly or
    // through its underlying type. Require a complete, consistent encoding.
    auto underlying=referenced(die);
    if(dwarf_attr(&die,DW_AT_type,&attr) && !underlying)return false;
    if(underlying) {
      Dwarf_Word underlyingBytes=0;
      if(dwarf_tag(&*underlying)!=DW_TAG_base_type || dwarf_haschildren(&*underlying) ||
          !number(*underlying,DW_AT_byte_size,underlyingBytes) || underlyingBytes!=bytes ||
          !number(*underlying,DW_AT_encoding,encoding))return false;
      Dwarf_Word direct=0;
      if(dwarf_attr(&die,DW_AT_encoding,&attr) &&
          (!number(die,DW_AT_encoding,direct) || direct!=encoding))return false;
    } else if(!number(die,DW_AT_encoding,encoding))return false;
    bool sign=encoding==DW_ATE_signed || encoding==DW_ATE_signed_char;
    if((!sign && encoding!=DW_ATE_unsigned && encoding!=DW_ATE_unsigned_char) ||
        sign!=bool(btf_kflag(type)))return false;
    unsigned index=0;Dwarf_Die value;
    if(!dwarf_child(&die,&value))do {
      if(dwarf_tag(&value)!=DW_TAG_enumerator || dwarf_haschildren(&value) ||
          index>=btf_vlen(type) || !dwarf_attr(&value,DW_AT_const_value,&attr))return false;
      const char *name=dwarf_diename(&value);uint64_t number;
      if(sign) {
        Dwarf_Sword n;if(dwarf_formsdata(&attr,&n))return false;
        if(bytes<8 && (n<-(int64_t(1)<<(bytes*8-1)) ||
            n>=(int64_t(1)<<(bytes*8-1))))return false;
        number=uint64_t(n);
      } else {
        Dwarf_Word n;if(dwarf_formudata(&attr,&n) ||
            (bytes<8 && n>=(uint64_t(1)<<(bytes*8))))return false;
        number=n;
      }
      unsigned offset;uint64_t native;
      if(btf_is_enum64(type)) {
        auto entry=btf_enum64(type)[index];offset=entry.name_off;
        native=(uint64_t(entry.val_hi32)<<32)|entry.val_lo32;
      } else {
        auto entry=btf_enum(type)[index];offset=entry.name_off;
        native=sign?uint64_t(int64_t(entry.val)):uint64_t(uint32_t(entry.val));
      }
      if(!name || llvm::StringRef(name)!=btf__name_by_offset(image.data,offset) ||
          number!=native)return false;
      ++index;
    } while(!dwarf_siblingof(&value,&value));
    return index==btf_vlen(type);
  }
  bool array(Dwarf_Die element,const std::vector<uint64_t> &dimensions,
      unsigned id,bool anchored) {
    for(uint64_t count:dimensions) {
      auto *type=image.type(id);
      if(!type || !btf_is_array(type) || image.storageDeclTags.count(id) ||
          count!=btf_array(type)->nelems)return false;
      id=btf_array(type)->type;
    }
    return matches(element,id,anchored);
  }
  bool projectionTags(unsigned id) const {
    auto found=image.storageDeclTags.find(id);
    if(found==image.storageDeclTags.end())return true;
    if(!scalarProjection)return false;
    for(auto [flag,index,text]:found->second) {
      unsigned alignment=cell_abi_alignment_tag(text.c_str());
      if(flag || index!=-1 || !alignment || alignment==~0u)return false;
    }
    return cell_abi_type_alignment(image.data,id)!=~0u;
  }
  bool projectionAnnotation(Dwarf_Die die,unsigned id) const {
    if(!scalarProjection || dwarf_tag(&die)!=llvm::dwarf::DW_TAG_LLVM_annotation ||
        dwarf_haschildren(&die))return false;
    const char *kind=dwarf_diename(&die);Dwarf_Attribute attribute;
    const char *text=dwarf_attr(&die,DW_AT_const_value,&attribute)?dwarf_formstring(&attribute):nullptr;
    unsigned alignment=text?cell_abi_alignment_tag(text):0;
    return kind && llvm::StringRef(kind)=="btf_decl_tag" && alignment && alignment!=~0u &&
        alignment==cell_abi_type_alignment(image.data,id);
  }
  bool compare(Dwarf_Die die,unsigned id,bool anchored,bool pointerTarget) {
    auto *type=image.type(id);
    if(!type || !projectionTags(id))return false;
    unsigned tag=dwarf_tag(&die),kind=btf_kind(type);
    const char *raw=dwarf_diename(&die);std::string name=raw?raw:"";
    Dwarf_Word bytes=0;
    if(tag==DW_TAG_enumeration_type)
      return (!name.empty() || anchored) && name==image.name(id) && enumeration(die,id);
    if(tag==DW_TAG_base_type) {
      if(!btf_is_int(type) || name!=image.name(id) || dwarf_haschildren(&die) ||
          !number(die,DW_AT_byte_size,bytes) || !bytes || bytes>8 ||
          type->size!=bytes || btf_int_bits(type)!=bytes*8 || btf_int_offset(type))return false;
      Dwarf_Word encoding=0;if(!number(die,DW_AT_encoding,encoding))return false;
      unsigned flags;
      switch(encoding) {
        case DW_ATE_boolean:flags=BTF_INT_BOOL;break;
        case DW_ATE_signed:flags=BTF_INT_SIGNED;break;
        case DW_ATE_unsigned:flags=0;break;
        case DW_ATE_signed_char:flags=BTF_INT_SIGNED|BTF_INT_CHAR;break;
        case DW_ATE_unsigned_char:flags=BTF_INT_CHAR;break;
        default:return false;
      }
      // Native BTF commonly omits the optional CHAR display marker. Keep
      // the C name, sign, boolean encoding and complete bit extent exact.
      return (btf_int_encoding(type)&~BTF_INT_CHAR)==(flags&~BTF_INT_CHAR);
    }
    if(tag==DW_TAG_subroutine_type) {
      // A stored C function pointer retains its complete prototype. Matching
      // its description supplies no permission to call it indirectly.
      Dwarf_Attribute attr;bool prototyped=false;Dwarf_Word convention=0;
      if(!btf_is_func_proto(type) || !dwarf_attr(&die,DW_AT_prototyped,&attr) ||
          dwarf_formflag(&attr,&prototyped) || !prototyped ||
          (dwarf_attr(&die,DW_AT_calling_convention,&attr) &&
           (!number(die,DW_AT_calling_convention,convention) || convention!=DW_CC_normal)))return false;
      auto result=referenced(die);
      if(dwarf_attr(&die,DW_AT_type,&attr) && !result)return false;
      if(result ? !matches(*result,type->type,anchored) : bool(type->type))return false;
      unsigned index=0;bool variadic=false;Dwarf_Die parameter;
      if(!dwarf_child(&die,&parameter))do {
        if(variadic || dwarf_haschildren(&parameter) || index>=btf_vlen(type))return false;
        auto native=btf_params(type)[index++];
        if(dwarf_tag(&parameter)==DW_TAG_unspecified_parameters) {
          if(native.type || native.name_off || dwarf_attr(&parameter,DW_AT_type,&attr))return false;
          variadic=true;continue;
        }
        auto argument=referenced(parameter);
        if(dwarf_tag(&parameter)!=DW_TAG_formal_parameter || !argument || !native.type ||
            !matches(*argument,native.type,anchored))return false;
      } while(!dwarf_siblingof(&parameter,&parameter));
      return index==btf_vlen(type);
    }
    if(tag==DW_TAG_typedef || tag==DW_TAG_const_type ||
        tag==DW_TAG_volatile_type || tag==DW_TAG_restrict_type || tag==DW_TAG_pointer_type) {
      unsigned expected=tag==DW_TAG_typedef?BTF_KIND_TYPEDEF:
          tag==DW_TAG_const_type?BTF_KIND_CONST:tag==DW_TAG_volatile_type?BTF_KIND_VOLATILE:
          tag==DW_TAG_restrict_type?BTF_KIND_RESTRICT:BTF_KIND_PTR;
      if(kind!=expected || (tag==DW_TAG_typedef && name!=image.name(id)))return false;
      if(tag!=DW_TAG_pointer_type && dwarf_haschildren(&die)) {
        Dwarf_Die annotation;
        if(dwarf_child(&die,&annotation))return false;
        do {if(!projectionAnnotation(annotation,id))return false;}
        while(!dwarf_siblingof(&annotation,&annotation));
      }
      unsigned target=type->type;
      if(tag==DW_TAG_pointer_type) {
        // Clang represents pointer type tags as annotation children. Match
        // the complete ordered native chain; a missing or unknown annotation
        // cannot erase a storage contract, including on a void pointer.
        Dwarf_Die annotation;
        if(!dwarf_child(&die,&annotation))do {
          Dwarf_Attribute value;
          const char *kind=dwarf_diename(&annotation);
          const char *text=dwarf_attr(&annotation,DW_AT_const_value,&value) ?
              dwarf_formstring(&value):nullptr;
          auto *qualifier=image.type(target);
          if(dwarf_tag(&annotation)!=llvm::dwarf::DW_TAG_LLVM_annotation ||
              dwarf_haschildren(&annotation) || !kind ||
              llvm::StringRef(kind)!="btf_type_tag" || !text || !*text ||
              !qualifier || !btf_is_type_tag(qualifier) ||
              image.storageDeclTags.count(target) || image.name(target)!=text)return false;
          target=qualifier->type;
        } while(!dwarf_siblingof(&annotation,&annotation));
        if(auto *remaining=image.type(target);remaining && btf_is_type_tag(remaining))return false;
        Dwarf_Die unit;uint8_t addressSize=0;Dwarf_Attribute addressClass;
        if(!dwarf_diecu(&die,&unit,&addressSize,nullptr) || addressSize!=8 ||
            dwarf_attr(&die,DW_AT_address_class,&addressClass) ||
            (number(die,DW_AT_byte_size,bytes) && bytes!=8))return false;
        // Scalar projection checks the enclosing layout and pointer slot's
        // annotations/width, but never exports a pointer or pointee proof.
        if(scalarProjection)return true;
      }
      // A unique named alias fixes its native child ID, including an
      // anonymous record. Carry that identity along the matched type edge.
      bool childAnchored=anchored || (tag==DW_TAG_typedef && !name.empty() &&
          image.find(BTF_KIND_TYPEDEF,name).size()==1);
      auto child=referenced(die);Dwarf_Attribute declared;
      if(dwarf_attr(&die,DW_AT_type,&declared) && !child)return false;
      // DWARF omits DW_AT_type for void, including qualified/aliased void.
      // BTF encodes that same leaf as type 0. Retain every wrapper and only
      // accept the absent leaf in a pointer target, never as stored bytes.
      return child ? matches(*child,target,childAnchored,tag==DW_TAG_pointer_type || pointerTarget) :
          !target && (tag==DW_TAG_pointer_type || pointerTarget);
    }
    if(tag==DW_TAG_array_type) {
      if(!btf_is_array(type))return false;
      auto element=referenced(die);if(!element)return false;
      std::vector<uint64_t> dimensions;Dwarf_Die child;
      if(dwarf_child(&die,&child))return false;
      do {
        if(dwarf_tag(&child)!=DW_TAG_subrange_type || dwarf_haschildren(&child))return false;
        Dwarf_Word lower=0,count=0;Dwarf_Attribute bound;
        if(dwarf_attr(&child,DW_AT_lower_bound,&bound) &&
            (!number(child,DW_AT_lower_bound,lower) || lower))return false;
        if(!number(child,DW_AT_count,count)) {
          if(dwarf_attr(&child,DW_AT_count,&bound))return false;
          if(number(child,DW_AT_upper_bound,count)) {
            if(count==UINT64_MAX)return false;
            ++count;
          } else if(dwarf_attr(&child,DW_AT_upper_bound,&bound))return false;
        }
        // An unsized C array and BTF's zero-bound array describe the same
        // element type, without establishing an allocation extent. Dynamic
        // bounds and strides cannot be converted into a constant count.
        Dwarf_Word extent=0;
        if(count>UINT32_MAX || (!count &&
            (dwarf_attr(&child,DW_AT_byte_stride,&bound) ||
             dwarf_attr(&child,DW_AT_bit_stride,&bound) ||
             dwarf_attr(&die,DW_AT_byte_stride,&bound) ||
             dwarf_attr(&die,DW_AT_bit_stride,&bound) ||
             (dwarf_attr(&die,DW_AT_byte_size,&bound) &&
              (!number(die,DW_AT_byte_size,extent) || extent)))))return false;
        dimensions.push_back(count);
      } while(!dwarf_siblingof(&child,&child));
      return array(*element,dimensions,id,anchored);
    }
    if(tag!=DW_TAG_structure_type && tag!=DW_TAG_union_type)return false;
    unsigned recordKind=tag==DW_TAG_structure_type?BTF_KIND_STRUCT:BTF_KIND_UNION;
    if((name.empty() && !anchored) || name!=image.name(id))return false;
    Dwarf_Attribute annotation;
    if(dwarf_attr(&die,DW_AT_declaration,&annotation)) {
      // A pointer's declared target embeds no record layout. A matched
      // enclosing field or unique alias already fixes the exact native
      // child ID; an unanchored name still requires a unique native type.
      // Complete objects and annotations retain all their layout/contracts.
      bool declaration=false;Dwarf_Attribute size;
      if(kind!=recordKind &&
          (kind!=BTF_KIND_FWD || bool(btf_kflag(type))!=(tag==DW_TAG_union_type)))return false;
      auto candidates=image.find(kind,name);
      return pointerTarget && !name.empty() && !dwarf_haschildren(&die) &&
          !dwarf_attr(&die,DW_AT_byte_size,&size) &&
          !dwarf_formflag(&annotation,&declaration) && declaration &&
          ((candidates.size()==1 && candidates.front()==id) ||
           (anchored && kind==recordKind)) &&
          (kind!=BTF_KIND_FWD || image.find(recordKind,name).empty());
    }
    if(kind!=recordKind)return false;
    if(!number(die,DW_AT_byte_size,bytes) || bytes!=type->size)return false;
    unsigned index=0;Dwarf_Die member;
    if(!dwarf_child(&die,&member))do {
      // C places nested type definitions beside members in DWARF. They
      // occupy no field slot; every actual member still follows DW_AT_type
      // into the complete comparison, including these anonymous records.
      unsigned memberTag=dwarf_tag(&member);
      if(projectionAnnotation(member,id))continue;
      if(memberTag==DW_TAG_structure_type || memberTag==DW_TAG_union_type ||
          memberTag==DW_TAG_enumeration_type)continue;
      if(memberTag!=DW_TAG_member || dwarf_haschildren(&member) ||
          index>=btf_vlen(type) ||
          dwarf_attr(&member,DW_AT_bit_offset,&annotation))return false;
      const char *field=dwarf_diename(&member);auto native=btf_members(type)[index];
      // Anonymous members are real graph edges, not flattened fields. The
      // enclosing matched record fixes the exact native child identity.
      if(llvm::StringRef(field?field:"")!=btf__name_by_offset(image.data,native.name_off))return false;
      Dwarf_Word offset=0;
      bool location=number(member,DW_AT_data_member_location,offset);
      unsigned width=btf_member_bitfield_size(type,index);
      if(width) {
        // A bitfield occupies its declared bit span, not its integer's full
        // storage word. DWARF's data bit offset and BTF's member bit offset
        // both describe that span relative to the enclosing record.
        Dwarf_Word bits=0;
        if(dwarf_attr(&member,DW_AT_data_member_location,&annotation) ||
            !number(member,DW_AT_bit_size,bits) || bits!=width ||
            !number(member,DW_AT_data_bit_offset,offset) ||
            offset!=btf_member_bit_offset(type,index) ||
            offset>bytes*8 || bits>bytes*8-offset)return false;
        unsigned scalar=image.strip(native.type);auto *storage=image.type(scalar);
        if(!storage || (!btf_is_int(storage) && !btf_is_enum(storage) &&
            !btf_is_enum64(storage)) || width>uint64_t(storage->size)*8)return false;
      } else {
        if(dwarf_attr(&member,DW_AT_bit_size,&annotation) ||
            dwarf_attr(&member,DW_AT_data_bit_offset,&annotation) ||
            (tag==DW_TAG_structure_type && !location) ||
            (!location && dwarf_attr(&member,DW_AT_data_member_location,&annotation)))return false;
        if(offset>UINT64_MAX/8 || offset*8!=btf_member_bit_offset(type,index))return false;
      }
      auto child=referenced(member);
      if(!child || !matches(*child,native.type,true))return false;
      ++index;
    } while(!dwarf_siblingof(&member,&member));
    if(index!=btf_vlen(type))return false;
    records.push_back({die,id});return true;
  }
  bool matches(Dwarf_Die die,unsigned id,bool anchored=false,bool pointerTarget=false) {
    auto key=std::make_tuple(reinterpret_cast<uintptr_t>(die.addr),id,anchored,pointerTarget);
    if(auto old=matched.find(key);old!=matched.end())return old->second;
    // Recursive edges close at the same type pair and comparison mode.
    // Every reachable local comparison must pass before the root succeeds;
    // graph depth neither establishes nor prevents a complete comparison.
    matched[key]=true;pending.push_back({die,id,anchored,pointerTarget});
    if(checking)return true;
    checking=true;
    while(!pending.empty()) {
      auto next=pending.back();pending.pop_back();
      if(!compare(next.die,next.id,next.anchored,next.pointerTarget)) {
        pending.clear();matched.clear();records.clear();checking=false;
        return false;
      }
    }
    checking=false;return true;
  }
public:
  explicit DirectStorageTypes(BTF &types):image(types) {}
  // A split location denotes one complete scalar subobject, never padding,
  // pointer bits, a union alternative or part of an integer/bitfield.
  unsigned scalarFragment(unsigned id,uint64_t offset,uint64_t bytes,
      std::set<unsigned> seen={}) {
    llvm::SaveAndRestore<bool> projection(scalarProjection,true);
    if(!id || !seen.insert(id).second || !projectionTags(id))return 0;
    auto *type=image.type(id);if(!type)return 0;
    if(btf_is_typedef(type))return scalarFragment(type->type,offset,bytes,seen);
    if(btf_is_int(type))return !offset && type->size==bytes &&
        !btf_int_offset(type) && btf_int_bits(type)==bytes*8 &&
        !(btf_int_encoding(type)&BTF_INT_BOOL) ? id:0;
    if(btf_is_array(type)) {
      auto *array=btf_array(type);auto size=btf__resolve_size(image.data,array->type);
      if(size<=0 || offset/size>=array->nelems)return 0;
      return scalarFragment(array->type,offset%size,bytes,seen);
    }
    if(!btf_is_struct(type) || offset>type->size || bytes>type->size-offset)return 0;
    unsigned result=0,covering=0;
    for(unsigned i=0;i<btf_vlen(type);++i) {
      auto member=btf_members(type)[i];auto size=btf__resolve_size(image.data,member.type);
      unsigned bits=btf_member_bit_offset(type,i);
      if(bits%8 || size<=0 || bits/8>offset || offset-bits/8>=uint64_t(size))continue;
      if(++covering!=1 || btf_member_bitfield_size(type,i))return 0;
      result=scalarFragment(member.type,offset-bits/8,bytes,seen);
    }
    return result;
  }
  unsigned scalarFragment(Dwarf_Die die,uint64_t offset,uint64_t bytes) {
    llvm::SaveAndRestore<bool> projection(scalarProjection,true);
    return scalarFragment(find(die),offset,bytes);
  }
  unsigned find(Dwarf_Die die) {
    unsigned tag=dwarf_tag(&die),kind=0;
    switch(tag) {
      case DW_TAG_base_type:kind=BTF_KIND_INT;break;
      case DW_TAG_typedef:kind=BTF_KIND_TYPEDEF;break;
      case DW_TAG_const_type:kind=BTF_KIND_CONST;break;
      case DW_TAG_volatile_type:kind=BTF_KIND_VOLATILE;break;
      case DW_TAG_restrict_type:kind=BTF_KIND_RESTRICT;break;
      case DW_TAG_pointer_type:kind=BTF_KIND_PTR;break;
      case DW_TAG_array_type:kind=BTF_KIND_ARRAY;break;
      case DW_TAG_structure_type:kind=BTF_KIND_STRUCT;break;
      case DW_TAG_union_type:kind=BTF_KIND_UNION;break;
      case DW_TAG_enumeration_type:kind=BTF_KIND_ENUM;break;
      default:return 0;
    }
    const char *raw=dwarf_diename(&die);std::string name=raw?raw:"";
    unsigned result=0;
    auto candidates=image.find(kind,name);
    if(tag==DW_TAG_enumeration_type) {
      auto wide=image.find(BTF_KIND_ENUM64,name);candidates.insert(candidates.end(),wide.begin(),wide.end());
    }
    for(unsigned id:candidates) {
      // Coinductive assumptions belong to one complete root comparison.
      // A failed root must never leave a successful dependent cycle cached.
      matched.clear();records.clear();if(!matches(die,id))continue;
      bool unique=true;
      if(kind!=BTF_KIND_STRUCT && kind!=BTF_KIND_UNION) {
        auto reached=records;
        for(auto [record,native]:reached) {
          // Anonymous records have no independent nominal identity. Their
          // complete fields were compared through the enclosing graph edge.
          if(image.name(native).empty())continue;
          for(unsigned other:image.find(btf_kind(image.type(native)),image.name(native))) {
            if(other==native)continue;
            matched.clear();records.clear();
            if(matches(record,other)){unique=false;break;}
          }
          if(!unique)break;
        }
      }
      if(!unique)continue;
      if(result) {
        std::set<std::pair<unsigned,unsigned>> graph;
        if(!image.sameGraph(result,id,graph))return 0;
        // Duplicate nominal records are different native interfaces.
        for(auto [a,b]:graph)if(a!=b && (btf_is_struct(image.type(a)) || btf_is_union(image.type(a))))return 0;
      } else result=id;
    }
    return result;
  }
};
} // namespace ebpfos::native_set
