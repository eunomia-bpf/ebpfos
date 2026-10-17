// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
#include <algorithm>
#include <cstdint>
struct Case {unsigned id;std::string list,option;bool null_option;};
inline std::vector<Case> cases() {
 std::vector<Case> out;auto add=[&](std::string list,std::string option,bool null=false){if(list.size()>=8192 || option.size()>=8192)__builtin_trap();out.push_back({unsigned(out.size()),std::move(list),std::move(option),null});};
 std::string x64(64,'x'),x128(128,'x'),high(64,char(0xff));
 add(x64+",y",x64);add("a,"+x64+",q",x64);add(x64+"Q,a",x64);
 add(x64+"Q"+std::string(63,'x')+",q",x128);add("a,"+x64+"Q"+std::string(63,'x')+",q",x128);add(high+",y",high);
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
