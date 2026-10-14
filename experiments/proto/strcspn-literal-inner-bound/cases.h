// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <string>
#include <algorithm>
#include "fixture.h"
struct Case {unsigned id,literal;std::string name,bytes;};
static std::vector<Case> cases(const LiteralData &data){
 std::vector<Case> out;
 for(unsigned literal=0;literal<data.count;literal++){
  unsigned char reject=data.literals[literal].bytes[0];
  auto add=[&](std::string name,std::string bytes){if(bytes.size()+1>INPUT_BYTES)__builtin_trap();out.push_back({unsigned(out.size()),literal,name,bytes});};
  add("empty","");
  for(unsigned b=1;b<=255;b++){
   add("byte-"+std::to_string(b),std::string(1,char(b)));
   add("byte-tail-"+std::to_string(b),std::string(1,char(b))+char(reject)+"tail");
  }
  for(unsigned size:{1u,2u,7u,15u,31u,63u,127u,257u,511u,1023u}){
   std::string prefix;for(unsigned i=0;i<size;i++){unsigned char c=1+(i*37)%255;if(c==reject)c=reject==255?1:reject+1;prefix.push_back(char(c));}
   add("absent-"+std::to_string(size),prefix);
   for(unsigned position:{0u,size/2,size-1}){auto s=prefix;s[position]=char(reject);add("match-"+std::to_string(size)+"-"+std::to_string(position),s);}
   add("terminator-"+std::to_string(size),prefix+std::string(1,'\0')+char(reject)+"unread");
  }
  for(unsigned tail=0;tail<16;tail++)add("nul-tail-"+std::to_string(tail),std::string(1,'\0')+std::string(tail,char(reject)));
 }
 return out;
}
static U64 reference(const Case &c,const LiteralData &data){
 U64 n=0;for(unsigned char byte:c.bytes){if(!byte)break;auto &literal=data.literals[c.literal];if(std::find(literal.bytes,literal.bytes+literal.size-1,byte)!=literal.bytes+literal.size-1)break;n++;}return n;
}
static void initialize(Store &s,const Case &c,const LiteralData &data,U64 inputAddress,U64 rejectAddress){
 s={};std::fill(std::begin(s.input),std::end(s.input),0xa5);std::fill(std::begin(s.reject),std::end(s.reject),0xa5);
 memcpy(s.input,c.bytes.c_str(),c.bytes.size()+1);memcpy(s.reject,data.literals[c.literal].bytes,data.literals[c.literal].size);
 s.frame[1]=inputAddress;s.frame[2]=rejectAddress;s.frame[5]=RESULT_SENTINEL;
}
