// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
#include <cstdint>
struct Case {unsigned id,base;std::string input;};
inline std::string padded(unsigned length,char last){return std::string(length-1,'0')+last;}
inline std::vector<Case> cases(){
 std::vector<Case> out={{0,10,padded(255,'1')},{1,10,padded(255,'2')},
 {2,10,padded(255,'0')},{3,10,padded(255,'2')},
 {4,10,padded(255,'1')},{5,10,padded(255,'0')},
 {6,2,std::string(63,'1')},{7,8,padded(63,'7')},
 {8,8,padded(63,'7')},{9,16,padded(63,'f')},
 {10,0,std::string("0x")+padded(255,'a')},{11,10,padded(255,'3')},
 {12,10,std::string(255,'1')},{13,10,"123x"},
 {14,10,padded(255,'1')},{15,10,""}};
 for(const auto &c:out)if(c.input.size()+1>INPUT_BYTES)__builtin_trap();
 return out;
}
struct Reference {int result;U64 value,local;unsigned parsed,radix,offset;};
inline Reference reference(const Case &c){unsigned base=c.base,offset=0;if(!base){if(c.input[0]=='0'){bool hex=false;if((c.input.c_str()[1]|32)=='x'){unsigned ch=(unsigned char)c.input.c_str()[2],lower=ch|32;hex=(ch>='0' && ch<='9') || (lower>='a' && lower<='f');}base=((c.input.c_str()[1]|32)=='x' && hex)?16:8;}else base=10;}if(base==16 && c.input[0]=='0' && (c.input.c_str()[1]|32)=='x')offset=2;U64 value=0;unsigned parsed=0;bool overflow=false;for(unsigned i=offset;;i++){unsigned ch=(unsigned char)c.input.c_str()[i],lower=ch|32,digit;if(ch>='0' && ch<='9')digit=ch-'0';else if(lower>='a' && lower<='f')digit=lower-'a'+10;else break;if(digit>=base)break;if(value>(~U64(0)-digit)/base)overflow=true;value=value*base+digit;parsed++;}int result;if(overflow)result=-34;else if(!parsed)result=-22;else{unsigned end=offset+parsed;if(c.input.c_str()[end]=='\n')end++;result=c.input.c_str()[end]?-22:0;}return {result,result?0x2468ace013579bdfULL:value,value,parsed,base,offset};}
