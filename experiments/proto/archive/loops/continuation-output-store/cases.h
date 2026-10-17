// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
#include <cstdint>
struct Case {unsigned id,base;std::string input;};
inline std::vector<Case> cases() {
 std::vector<Case> out;auto add=[&](unsigned base,std::string input){if(input.size()>=INPUT_BYTES)__builtin_trap();out.push_back({unsigned(out.size()),base,std::move(input)});};
 for(unsigned base:{2u,8u,10u,16u})for(auto s:{"","0","1","7","8","9","10","ff","FF","100","18446744073709551615","18446744073709551616","ffffffffffffffff","10000000000000000","0x10","123xyz","-1","+1"," 1","09"})add(base,s);
 for(unsigned base:{2u,8u,10u,16u})for(unsigned n:{1u,16u,63u,255u}){add(base,std::string(n,'1'));add(base,std::string(n,'0'));}
 for(unsigned byte=0;byte<256;byte++){add(16,std::string(1,char(byte))+"1unread");add(16,"1"+std::string(1,char(byte))+"unread");}
 return out;
}
struct Reference {U64 result,value;};
inline Reference reference(const Case &c){U64 value=0;unsigned result=0;for(unsigned i=0;;i++){unsigned ch=(unsigned char)c.input.c_str()[i],lower=ch|32,digit;if(ch>='0' && ch<='9')digit=ch-'0';else if(lower>='a' && lower<='f')digit=lower-'a'+10;else break;if(digit>=c.base)break;if(value>(~U64(0)-digit)/c.base)result|=0x80000000u;value=value*c.base+digit;result++;}return {result,value};}
