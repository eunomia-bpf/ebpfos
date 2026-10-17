// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
#include <cstdint>
#include <algorithm>
struct Case {unsigned id;std::string left,right;uint64_t count;int difference;unsigned prefix;};
inline std::vector<Case> cases() {
 std::vector<Case> out;auto add=[&](std::string a,std::string b,uint64_t count,int d,unsigned prefix){if(a.size()>=8192 || b.size()>=8192)__builtin_trap();out.push_back({unsigned(out.size()),std::move(a),std::move(b),count,d,prefix});};
 for(unsigned prefix:{0u,1u,16u,63u,255u})for(int d=-255;d<=255;d++) {
  std::string equal(prefix,'x'),a=equal+char(d>0?d:0),b=equal+char(d<0?-d:0);a.append("\0unread",7);b.append("\0unread",7);add(a,b,prefix+1,d,prefix);
 }
 for(bool reverse:{false,true})for(uint64_t high:{0ULL,0x123400000000ULL})for(unsigned count:{0u,1u,16u,255u,256u,257u}) {
  std::string a(255,'x'),b=a;a+=char(0);b+=char(255);if(reverse)std::swap(a,b);add(a,b,high|count,reverse?255:-255,255);
 }
 return out;
}
inline U64 reference(const Case &c) {
 uint32_t count=c.count;for(uint32_t i=0;i<count;i++){unsigned a=(unsigned char)c.left.c_str()[i],b=(unsigned char)c.right.c_str()[i];if(a!=b)return U64(int64_t(a<b?-1:1));if(!a)return 0;}return 0;
}
