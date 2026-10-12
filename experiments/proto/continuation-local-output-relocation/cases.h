// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
#include <cstdint>
struct Case {unsigned id,base;std::string input;};
inline std::vector<Case> cases(){
 std::vector<std::string> texts={"","0","1","123","123\n","123\n\n","123x","-1","+1","0x1","0Xff","077","08","0x","ff","FF\n","18446744073709551615","18446744073709551616","10000000000000000",std::string(63,'1'),std::string(255,'1'),std::string(255,'0'),std::string(254,'0')+'1',std::string("1\0unread",8),std::string("1")+char(255)+'x'};
 std::vector<Case> out;
 for(unsigned base:{0u,2u,8u,10u,16u})for(const auto &text:texts){if(text.size()+1>INPUT_BYTES)__builtin_trap();out.push_back({unsigned(out.size()),base,text});}
 return out;
}
struct Reference {int result;U64 value,local;unsigned parsed,radix,offset;};
inline Reference reference(const Case &c){unsigned base=c.base,offset=0;if(!base){if(c.input[0]=='0'){bool hex=false;if((c.input.c_str()[1]|32)=='x'){unsigned ch=(unsigned char)c.input.c_str()[2],lower=ch|32;hex=(ch>='0' && ch<='9') || (lower>='a' && lower<='f');}base=((c.input.c_str()[1]|32)=='x' && hex)?16:8;}else base=10;}if(base==16 && c.input[0]=='0' && (c.input.c_str()[1]|32)=='x')offset=2;U64 value=0;unsigned parsed=0;bool overflow=false;for(unsigned i=offset;;i++){unsigned ch=(unsigned char)c.input.c_str()[i],lower=ch|32,digit;if(ch>='0' && ch<='9')digit=ch-'0';else if(lower>='a' && lower<='f')digit=lower-'a'+10;else break;if(digit>=base)break;if(value>(~U64(0)-digit)/base)overflow=true;value=value*base+digit;parsed++;}int result;if(overflow)result=-34;else if(!parsed)result=-22;else{unsigned end=offset+parsed;if(c.input.c_str()[end]=='\n')end++;result=c.input.c_str()[end]?-22:0;}return {result,result?0x2468ace013579bdfULL:value,value,parsed,base,offset};}
