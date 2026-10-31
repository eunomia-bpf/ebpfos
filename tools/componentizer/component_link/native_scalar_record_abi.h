// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include "../../../kernel/kernel/ebpfos/function_layout.h"
#include <algorithm>
#include <cstring>
#include <vector>

namespace ebpfos::component_link {
struct ScalarRecordWord { unsigned parameter, offset; bool record; };
inline const btf_type *scalarRecordType(const btf *types,unsigned id) {
  for(unsigned depth=0;depth<32;++depth) {
    auto *type=btf__type_by_id(types,id);
    if(!type || !btf_is_typedef(type))return type;
    id=type->type;
  }
  return nullptr;
}
inline bool scalarRecordTags(const btf *types,unsigned id,bool parameter) {
  for(unsigned i=1;auto *tag=btf__type_by_id(types,i);++i)
    if(btf_is_decl_tag(tag) && tag->type==id &&
       (!parameter || btf_decl_tag(tag)->component_idx>=0)) {
      unsigned alignment=cell_abi_decl_alignment(types,tag);
      if(alignment && alignment!=~0u && !btf_kflag(tag) &&
          btf_decl_tag(tag)->component_idx==-1 && cell_abi_type_alignment(types,id)!=~0u)continue;
      return true;
    }
  return false;
}
inline bool scalarRecordTypeTags(const btf *types,unsigned id) {
  for(unsigned depth=0;depth<32;++depth) {
    if(scalarRecordTags(types,id,false))return true;
    auto *type=btf__type_by_id(types,id);
    if(!type || !btf_is_typedef(type))return false;
    id=type->type;
  }
  return true;
}
inline bool scalarRecordWordType(const btf_type *type) {
  return type && type->size==8 &&
    ((btf_is_int(type) && btf_int_bits(type)==64 && !btf_int_offset(type) &&
      !(btf_int_encoding(type)&BTF_INT_BOOL)) || btf_is_enum64(type));
}
// An ordinary scalar occupies one argument register at its own C width.
// Record projections remain complete 64-bit words; booleans have a separate
// i1/byte convention and are intentionally excluded from this family.
inline unsigned scalarRecordScalarBits(const btf_type *t) {
  if(!t || (t->size!=1 && t->size!=2 && t->size!=4 && t->size!=8))return 0;
  if(btf_is_int(t))return btf_int_bits(t)==t->size*8 && !btf_int_offset(t) &&
      !(btf_int_encoding(t)&BTF_INT_BOOL)?t->size*8:0;
  return btf_is_enum(t)||btf_is_enum64(t)?t->size*8:0;
}
// A padding-free integer result occupies two x86 INTEGER eightbytes. Native
// fields can have different C widths; no field carries an address capability
// or an additional declaration contract.
inline bool nativeResult2Type(const btf *types,unsigned id) {
  if(scalarRecordTypeTags(types,id))return false;
  auto *t=scalarRecordType(types,id);
  if(!t || !btf_is_struct(t) || t->size!=16 || !btf_vlen(t))return false;
  unsigned offset=0;
  for(unsigned i=0;i<btf_vlen(t);++i) {
    auto &m=btf_members(t)[i];
    unsigned bits=scalarRecordScalarBits(scalarRecordType(types,m.type));
    if(!bits || offset%bits || btf_member_bit_offset(t,i)!=offset ||
        btf_member_bitfield_size(t,i) || scalarRecordTypeTags(types,m.type) ||
        bits>128-offset)return false;
    offset+=bits;
  }
  return offset==128;
}
inline bool nativeResult2Tag(const btf *types,unsigned function) {
  for(unsigned i=1;auto *t=btf__type_by_id(types,i);++i)
    if(btf_is_decl_tag(t) && t->type==function && btf_decl_tag(t)->component_idx==-1 &&
        !std::strcmp(btf__name_by_offset(types,t->name_off),"ebpfos:native-result2"))return true;
  return false;
}
inline bool nativeResult2Register(const btf *native,unsigned result,
                                  const btf *compiled,unsigned actual,unsigned function) {
  return nativeResult2Type(native,result) && nativeResult2Tag(compiled,function) &&
    !scalarRecordTypeTags(compiled,actual) &&
    scalarRecordWordType(scalarRecordType(compiled,actual));
}
// Recursively classify one x86 INTEGER eightbyte. Byte padding carries no
// field authority. Unaligned ordinary fields, floating classes, qualifiers
// and all record/field contracts stay excluded.
// Full logical records retain named bit intervals. The typed word projector
// may request pointer-field alignment while retaining each pointer separately;
// scalar-result and legacy reduced-scalar callers keep pointers excluded.
inline unsigned integerRecordAlignment(const btf *types,unsigned id,unsigned &bytes,
                                        unsigned depth=0,unsigned limit=8,bool namedBitfields=false,
                                        bool pointerFields=false) {
  if(scalarRecordTypeTags(types,id))return 0;
  auto *type=scalarRecordType(types,id);if(!type)return 0;
  if(pointerFields && btf_is_ptr(type)) {bytes=8;return 8;}
  if(btf_is_int(type)||btf_is_enum(type)||btf_is_enum64(type)) {
    bytes=type->size;
    if(bytes!=1 && bytes!=2 && bytes!=4 && bytes!=8)return 0;
    if(btf_is_int(type) && (btf_int_bits(type)!=bytes*8 || btf_int_offset(type)))return 0;
    return bytes;
  }
  if(depth>16)return 0;
  if(btf_is_array(type)) {
    auto *shape=btf_array(type);unsigned element=0;
    unsigned alignment=integerRecordAlignment(types,shape->type,element,depth+1,limit,namedBitfields,pointerFields);
    if(!alignment || !shape->nelems || element>limit/shape->nelems ||
        (shape->nelems>1 && element%alignment))return 0;
    bytes=element*shape->nelems;return alignment;
  }
  if((!btf_is_struct(type)&&!btf_is_union(type)) || !type->size ||
      type->size>limit || !btf_vlen(type))return 0;
  unsigned alignment=1,end=0;
  for(unsigned i=0;i<btf_vlen(type);++i) {
    unsigned size=0,offset=btf_member_bit_offset(type,i);
    unsigned width=btf_member_bitfield_size(type,i);
    unsigned member=integerRecordAlignment(types,btf_members(type)[i].type,size,depth+1,limit,namedBitfields,pointerFields);
    auto *leaf=scalarRecordType(types,btf_members(type)[i].type);
    if(width) {
      // Named bitfields occupy their declared interval, not an addressable
      // instance of their underlying storage type.
      if(!namedBitfields || !member || (!btf_is_int(leaf)&&!btf_is_enum(leaf)&&!btf_is_enum64(leaf)) ||
          width>size*8 || (btf_is_int(leaf)&&(btf_int_encoding(leaf)&BTF_INT_BOOL)&&width>1) ||
          offset>type->size*8 || width>type->size*8-offset ||
          (btf_is_union(type)?offset!=0:offset<end))return 0;
      end=offset+width;
    } else {
      if(!member || offset%(member*8) || offset>type->size*8 ||
          size*8>type->size*8-offset ||
          (btf_is_union(type)?offset!=0:offset<end))return 0;
      end=offset+size*8;
    }
    alignment=std::max(alignment,member);
  }
  unsigned declared=namedBitfields?cell_abi_type_alignment(types,id):0;
  if(declared==~0u)return 0;
  bytes=type->size;return declared?declared:alignment;
}
// Keep the existing public entry point: one-field wrappers are a subset of
// the same register class. Ordinary loading still checks the scalar result.
inline unsigned singleScalarRecordBits(const btf *types,unsigned id,unsigned depth=0) {
  auto *record=scalarRecordType(types,id);unsigned bytes=0;
  if(!record || (!btf_is_struct(record)&&!btf_is_union(record)) ||
      (record->size!=4 && record->size!=8))return 0;
  return integerRecordAlignment(types,id,bytes,depth)?bytes*8:0;
}
inline bool singleScalarRecordRegister(const btf *native,unsigned id,const btf *compiled,unsigned actual) {
  unsigned bits=singleScalarRecordBits(native,id);
  if(!bits || scalarRecordTypeTags(compiled,actual))return false;
  auto *type=scalarRecordType(compiled,actual);
  return type && btf_is_int(type) && type->size*8==bits && btf_int_bits(type)==bits &&
      !btf_int_offset(type) && !(btf_int_encoding(type)&BTF_INT_BOOL);
}
// x86-64 INTEGER records with one or two complete words already occupy the
// same argument registers as their scalar transport. No pointer fields,
// padding, floating classes, stack arguments or additional contracts enter.
inline bool scalarRecordWords(const btf *types,unsigned function,
                              std::vector<ScalarRecordWord> &words,bool result2=false) {
  auto *fn=btf__type_by_id(types,function);
  auto *proto=fn && btf_is_func(fn)?btf__type_by_id(types,fn->type):nullptr;
  if(!proto || !btf_is_func_proto(proto) || scalarRecordTags(types,function,true))return false;
  auto *result=scalarRecordType(types,proto->type);
  if(proto->type && !(result2 && nativeResult2Type(types,proto->type)) && (!result || !(btf_is_int(result)||btf_is_enum(result)||btf_is_enum64(result)) ||
      !result->size || result->size>8))return false;
  bool record=false;words.clear();
  for(unsigned i=0;i<btf_vlen(proto);++i) {
    auto id=btf_params(proto)[i].type;auto *type=scalarRecordType(types,id);
    if(scalarRecordTypeTags(types,id))return false;
    if(scalarRecordScalarBits(type))words.push_back({i,0,false});
    else {
      if(!type || !btf_is_struct(type) || (type->size!=8 && type->size!=16) ||
          btf_vlen(type)!=type->size/8)return false;
      for(unsigned j=0;j<btf_vlen(type);++j) {
        auto &member=btf_members(type)[j];
        if(btf_member_bit_offset(type,j)!=j*64 || btf_member_bitfield_size(type,j) ||
            scalarRecordTypeTags(types,member.type) ||
            !scalarRecordWordType(scalarRecordType(types,member.type)))return false;
        words.push_back({i,j*64,true});
      }
      record=true;
    }
    if(words.size()>5)return false;
  }
  return record;
}
inline bool scalarRecordInputs(const btf *native,unsigned ni,const btf *compiled,unsigned ci,bool result2=false) {
  std::vector<ScalarRecordWord> words;
  if(!scalarRecordWords(native,ni,words,result2) || scalarRecordTags(compiled,ci,true))return false;
  auto *fn=btf__type_by_id(compiled,ci);
  auto *proto=fn && btf_is_func(fn)?btf__type_by_id(compiled,fn->type):nullptr;
  if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=words.size())return false;
  auto *nativeProto=btf__type_by_id(native,btf__type_by_id(native,ni)->type);
  for(unsigned i=0;i<words.size();++i) {
    unsigned bits=words[i].record?64:scalarRecordScalarBits(scalarRecordType(native,
        btf_params(nativeProto)[words[i].parameter].type));
    if(scalarRecordTypeTags(compiled,btf_params(proto)[i].type) ||
        scalarRecordScalarBits(scalarRecordType(compiled,btf_params(proto)[i].type))!=bits)return false;
  }
  return true;
}
}
