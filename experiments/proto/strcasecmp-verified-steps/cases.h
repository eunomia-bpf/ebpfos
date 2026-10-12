// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <cstdint>
#include <string>
#include <vector>
struct Case {unsigned id;std::string a,b;};
inline unsigned fold(unsigned c) {
 return (c>='A' && c<='Z') || (c>=192 && c<=214) || (c>=216 && c<=222) ? c+32 : c;
}
inline std::vector<Case> cases() {
 std::vector<Case> out;auto add=[&](std::string a,std::string b){out.push_back({unsigned(out.size()),std::move(a),std::move(b)});};
 for(unsigned length:{0u,1u,15u,16u,63u,64u,255u,1023u,4095u,8191u}) {
  std::string a,b;for(unsigned i=0;i<length;i++){unsigned c=i%2?'A'+i%26:192+i%23;a+=char(c);b+=char(fold(c));}
  add(a,a);add(a,b);add(b,a);
  if(length){for(unsigned pos:{0u,length/2,length-1}){auto changed=b;changed[pos]='!';add(a,changed);add(changed,a);}add(a,b.substr(0,length/2));add(b.substr(0,length/2),a);}
 }
 for(unsigned byte=0;byte<256;byte++) {
  std::string a(1,char(byte)),b(1,char(fold(byte)));
  add(a,a);add(a,b);add(a,"A");add("A",a);add(a,"");add("",a);
 }
 for(unsigned pos:{0u,1u,15u,63u}) {
  std::string a(80,'A'),b(80,'a');a[pos]=0;b[79]='!';
  add(a,b);add(b,a);b[pos]=0;add(a,b);add(b,a);
 }
 uint64_t seed=0xaef039d875ULL;auto next=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
 for(unsigned i=0;i<128;i++) {
  std::string a,b;unsigned length=1+next()%96;for(unsigned j=0;j<length;j++)a+=char(1+next()%255);
  b=a;for(char &c:b)c=char(fold(static_cast<unsigned char>(c)));if(i&1)b[next()%length]=char(next()%256);add(a,b);add(b,a);
 }
 return out;
}
inline uint32_t event(unsigned kind,uint64_t index,unsigned value) {return uint32_t((index<<10)|(uint64_t(value)<<2)|kind);}
struct Expected {int result;std::vector<uint32_t> events;};
inline Expected reference(const Case &c) {
 Expected out={0,{}};
 for(uint64_t i=0;;i++) {
  unsigned a=static_cast<unsigned char>(c.a.c_str()[i]),b=static_cast<unsigned char>(c.b.c_str()[i]);
  out.events.push_back(event(0,i,a));out.events.push_back(event(2,a,fold(a)!=a));
  out.events.push_back(event(1,i,b));out.events.push_back(event(3,b,fold(b)!=b));
  a=fold(a);b=fold(b);if(a!=b || !a){out.result=int(a)-int(b);return out;}
 }
}
