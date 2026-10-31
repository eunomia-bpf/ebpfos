// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "integer_record_result.h"
#include <vector>
namespace ebpfos::native_set {
struct NativeWord { unsigned bits=0, pointer=0; };
inline bool nativeRecordWords(const btf *bt,unsigned id,unsigned offset,
                              std::array<NativeWord,2> &words,unsigned depth=0) {
 auto *t=component_link::scalarRecordType(bt,id);
 if(!t || depth>32)return false;
 if(btf_is_ptr(t)) {
  if(offset%64 || offset>=128 || words[offset/64].bits)return false;
  words[offset/64]={64,id};return true;
 }
 if(btf_is_int(t)||btf_is_enum(t)||btf_is_enum64(t)) {
  // An unaligned ordinary scalar makes the aggregate MEMORY. Bitfields
  // have their separate declared-interval proof below.
  if(!t->size || offset%(t->size*8))return false;
  unsigned end=offset+t->size*8;
  if(end>128)return false;
  for(unsigned w=offset/64;w<2 && w*64<end;++w) {
   if(words[w].pointer)return false;
   words[w].bits=std::max(words[w].bits,std::min(end,(w+1)*64)-w*64);
  }
  return true;
 }
 if(btf_is_array(t)) {
  auto *a=btf_array(t);long size=btf__resolve_size(bt,a->type);
  if(size<0 || (a->nelems && unsigned(size)>16/a->nelems))return false;
  for(unsigned i=0;i<a->nelems;++i)
   if(!nativeRecordWords(bt,a->type,offset+i*size*8,words,depth+1))return false;
  return true;
 }
 // GNU C empty unions, like empty structs, occupy no native word.
 if(btf_is_union(t) && !t->size)
  return !btf_vlen(t) && !component_link::scalarRecordTypeTags(bt,id);
 bool bitfields=false;
 if(btf_is_struct(t))for(unsigned i=0;i<btf_vlen(t);i++)
  bitfields|=btf_member_bitfield_size(t,i)!=0;
 if(btf_is_union(t)) {
  // Reuse the existing scalar INTEGER aggregate proof and bit intervals.
  // Overlapping alternatives do not create a pointer word.
  unsigned bytes=0;
  unsigned alignment=component_link::integerRecordAlignment(bt,id,bytes,0,16,true);
  if(!alignment || offset%(alignment*8) || offset>128 || bytes*8>128-offset)return false;
  std::array<unsigned,2> occupied{};
  integerRecordWords(bt,id,offset,occupied);
  for(unsigned word=0;word<2;word++) {
   if(occupied[word] && words[word].pointer)return false;
   words[word].bits=std::max(words[word].bits,occupied[word]);
  }
  return true;
 }
 if(!btf_is_struct(t) || t->size>16)return false;
 if(bitfields) {
  unsigned bytes=0;
  unsigned alignment=component_link::integerRecordAlignment(bt,id,bytes,0,16,true,true);
  if(!alignment || offset%(alignment*8) || offset>128 || bytes*8>128-offset)return false;
 }
 for(unsigned i=0;i<btf_vlen(t);++i) {
  auto &m=btf_members(t)[i];
  unsigned start=offset+btf_member_bit_offset(t,i),width=btf_member_bitfield_size(t,i);
  if(width) {
   std::array<unsigned,2> occupied{};
   integerRecordInterval(start,width,occupied);
   for(unsigned word=0;word<2;word++) {
    if(occupied[word] && words[word].pointer)return false;
    words[word].bits=std::max(words[word].bits,occupied[word]);
   }
  } else if(!nativeRecordWords(bt,m.type,start,words,depth+1))return false;
 }
 return true;
}
inline bool nativeWordMatches(llvm::Type *type,const NativeWord &word) {
 if(word.pointer)return type->isPointerTy();
 auto *integer=llvm::dyn_cast<llvm::IntegerType>(type);
 return integer && integer->getBitWidth()>=word.bits && integer->getBitWidth()<=64;
}
inline bool nativeRecordResult(const btf *bt,llvm::Type *physical,unsigned id) {
 auto *t=component_link::scalarRecordType(bt,id);
 if(!t || (!btf_is_struct(t) && !(btf_is_union(t) && !t->size) && !(btf_is_int(t) && t->size==16)) || t->size>16)return false;
 std::array<NativeWord,2> fields{};if(!nativeRecordWords(bt,id,0,fields))return false;
 std::vector<NativeWord> used;for(auto &w:fields)if(w.bits)used.push_back(w);
 if(used.empty())return physical->isVoidTy();
 if(used.size()==1)return nativeWordMatches(physical,used[0]);
 auto *record=llvm::dyn_cast<llvm::StructType>(physical);
 return used.size()==2 && record && record->getNumElements()==2 &&
        nativeWordMatches(record->getElementType(0),used[0]) &&
        nativeWordMatches(record->getElementType(1),used[1]);
}
}
