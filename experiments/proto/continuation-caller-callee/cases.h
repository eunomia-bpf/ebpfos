// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
#include <algorithm>
#include <cstdint>
struct Case {unsigned id;std::string list,option;bool null_option;};
inline std::vector<Case> cases() {
 std::vector<Case> out;auto add=[&](std::string list,std::string option,bool null=false){if(list.size()>=8192 || option.size()>=8192)__builtin_trap();out.push_back({unsigned(out.size()),std::move(list),std::move(option),null});};
 for(auto list:{"",",",",,","a","a,","a,,","a,b","a,,b",",a,b,","a=b,c"," a,a ","ab,a,abc","abc,abc,ab"})for(auto option:{"","a","b","c","ab","abc","a=b","a,","a,b","abc,ab"," ","a "})add(list,option);
 add("","",true);add(std::string("\0unread",7),"",true);
 for(unsigned n:{1u,2u,15u,16u,63u,64u,255u,1023u,4095u,8191u}) {
  std::string token(n,'x');add(token,token);if(n<8191)add(token,token+'Q');add(token,"Q");add(token,"");if(n>1)add(token,token.substr(0,n-1));
  for(unsigned pos:{0u,n/2,n-1}){auto option=token;option[pos]='Q';add(token,option);}
  if(n<8190){add(token+",Q","Q");add("Q,"+token,"Q");add(token+",",token);}
 }
 for(unsigned n:{1u,2u,15u,16u,63u,64u,255u,1023u,4095u}) {
  std::string list;for(unsigned i=0;i<n;i++)list+="x,";add(list,"Q");add(list,"x");add(list,"");if(list.size()+1<8192)add(list+'Q',"Q");
 }
 for(unsigned byte=0;byte<256;byte++) {
  std::string one(1,char(byte));add(one,one);add("x,"+one+",y",one);add(one+"x,"+one,one);add(one,"Q");
 }
 for(unsigned pos:{0u,1u,15u,63u,511u}) {
  std::string list(600,'a'),option(600,'a');list[pos]=0;option[pos]=0;add(list,option);add(list,"a");add("a,"+list,option);add(list,std::string("a\0z",3));
 }
 uint64_t seed=0x234ff037acULL;auto next=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
 for(unsigned n=0;n<128;n++) {
  std::string list,option;unsigned length=next()%256;for(unsigned i=0;i<length;i++)list+=char(next()%256);unsigned len=next()%32;for(unsigned i=0;i<len;i++)option+=char(next()%256);if(n%3==0)option="";if(n%3==1 && length)option=list.substr(next()%length,next()%32);add(list,option);
 }
 return out;
}
inline std::string visible(const std::string &s){return s.substr(0,s.find('\0'));}
inline bool reference(const Case &c) {
 auto list=visible(c.list);if(list.empty())return false;if(c.null_option)__builtin_trap();auto option=visible(c.option);size_t position=0;
 while(position<list.size()) {
  if(list.compare(position,option.size(),option)==0){position+=option.size();if(position==list.size() || list[position]==',')return true;}
  auto comma=list.find(',',position);if(comma==std::string::npos)return false;position=comma+1;
 }return false;
}
