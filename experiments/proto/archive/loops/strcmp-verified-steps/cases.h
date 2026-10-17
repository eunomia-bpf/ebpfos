// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <cstdint>
#include <string>
#include <vector>
struct Case {unsigned id;std::string a,b;};
inline std::vector<Case> cases() {
 std::vector<Case> out;
 auto add=[&](std::string a,std::string b){out.push_back({unsigned(out.size()),a,b});};
 for(unsigned length:{0u,1u,15u,16u,63u,64u,255u,1023u,4095u,8191u}) {
  std::string s(length,'a');add(s,s);
  if(length<8191){add(s,s+'a');add(s+'a',s);}
  else {add(s,s.substr(0,length-1));add(s.substr(0,length-1),s);}
  if(length)for(unsigned pos:{0u,length/2,length-1})for(unsigned byte:{1u,127u,128u,255u}) {
   auto t=s;t[pos]=char(byte);add(s,t);add(t,s);
  }
 }
 uint64_t seed=0xaef039d875ULL;auto next=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
 for(unsigned n=0;n<128;n++) {std::string a,b;unsigned length=next()%256;
  for(unsigned j=0;j<length;j++)a+=char(1+next()%255);b=a;if(length)b[next()%length]=char(1+next()%255);add(a,b);
 }
 return out;
}
inline int reference(const Case &c) {
 for(unsigned i=0;;i++) {unsigned a=static_cast<unsigned char>(c.a.c_str()[i]),b=static_cast<unsigned char>(c.b.c_str()[i]);if(a!=b)return a<b?-1:1;if(!a)return 0;}
}
