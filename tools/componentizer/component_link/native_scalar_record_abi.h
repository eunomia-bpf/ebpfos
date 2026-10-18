// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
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
       (!parameter || btf_decl_tag(tag)->component_idx>=0))return true;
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
// A one-field INTEGER wrapper has the same x86 argument/result register as its
// 32/64-bit scalar. It contributes neither an address nor an object extent.
// Reject padding, qualifiers, pointer fields and every record/field contract.
inline unsigned singleScalarRecordBits(const btf *types,unsigned id,unsigned depth=0) {
  if(depth>16 || scalarRecordTypeTags(types,id))return 0;
  auto *record=scalarRecordType(types,id);
  if(!record || !btf_is_struct(record) || (record->size!=4 && record->size!=8) ||
      btf_vlen(record)!=1 || btf_member_bit_offset(record,0) ||
      btf_member_bitfield_size(record,0))return 0;
  unsigned field=btf_members(record)[0].type;
  if(scalarRecordTypeTags(types,field))return 0;
  auto *leaf=scalarRecordType(types,field);
  if(!leaf || leaf->size!=record->size)return 0;
  if(btf_is_struct(leaf))return singleScalarRecordBits(types,field,depth+1);
  return btf_is_int(leaf) && btf_int_bits(leaf)==leaf->size*8 &&
      !btf_int_offset(leaf) && !(btf_int_encoding(leaf)&BTF_INT_BOOL) ? leaf->size*8:0;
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
                              std::vector<ScalarRecordWord> &words) {
  auto *fn=btf__type_by_id(types,function);
  auto *proto=fn && btf_is_func(fn)?btf__type_by_id(types,fn->type):nullptr;
  if(!proto || !btf_is_func_proto(proto) || scalarRecordTags(types,function,true))return false;
  auto *result=scalarRecordType(types,proto->type);
  if(proto->type && (!result || !(btf_is_int(result)||btf_is_enum(result)||btf_is_enum64(result)) ||
      !result->size || result->size>8))return false;
  bool record=false;words.clear();
  for(unsigned i=0;i<btf_vlen(proto);++i) {
    auto id=btf_params(proto)[i].type;auto *type=scalarRecordType(types,id);
    if(scalarRecordTypeTags(types,id))return false;
    if(scalarRecordWordType(type))words.push_back({i,0,false});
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
inline bool scalarRecordInputs(const btf *native,unsigned ni,const btf *compiled,unsigned ci) {
  std::vector<ScalarRecordWord> words;
  if(!scalarRecordWords(native,ni,words) || scalarRecordTags(compiled,ci,true))return false;
  auto *fn=btf__type_by_id(compiled,ci);
  auto *proto=fn && btf_is_func(fn)?btf__type_by_id(compiled,fn->type):nullptr;
  if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=words.size())return false;
  for(unsigned i=0;i<words.size();++i)
    if(scalarRecordTypeTags(compiled,btf_params(proto)[i].type) ||
        !scalarRecordWordType(scalarRecordType(compiled,btf_params(proto)[i].type)))return false;
  return true;
}
}
