// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
#include <cstdint>
struct Case {unsigned id,base,kind,word;std::string input;};
inline std::vector<Case> cases() {
 std::vector<Case> out;std::vector<std::string> texts={"","0","1","ff","123xyz","18446744073709551615","18446744073709551616","10000000000000000",std::string(63,'1'),std::string(255,'1'),std::string("1\0unread",8),std::string(15,'0')+'1',std::string("1")+char(255)+'x'};
 for(unsigned base:{2u,8u,10u,16u})for(const auto &text:texts)for(unsigned kind=0;kind<5;kind++) {
  size_t n=text.find('\0');if(n==std::string::npos)n=text.size();unsigned word=kind==0?INPUT_WORDS:kind==1?1:kind==2?1+n/8:kind==3?0:3+n/8;if(word>INPUT_WORDS || text.size()+1>INPUT_BYTES-INPUT_START)__builtin_trap();out.push_back({unsigned(out.size()),base,kind,word,text});
 }
 return out;
}
struct Reference {U64 result,value;};
inline Reference reference(const Case &c){U64 value=0;unsigned result=0;for(unsigned i=0;;i++){unsigned ch=(unsigned char)c.input.c_str()[i],lower=ch|32,digit;if(ch>='0' && ch<='9')digit=ch-'0';else if(lower>='a' && lower<='f')digit=lower-'a'+10;else break;if(digit>=c.base)break;if(value>(~U64(0)-digit)/c.base)result|=0x80000000u;value=value*c.base+digit;result++;}return {result,value};}
