// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
struct Case {unsigned id,base;std::string input;int result;unsigned value;};
inline std::vector<Case> cases(){
 std::vector<Case> out;auto add=[&](unsigned base,std::string s,int result,unsigned value){out.push_back({unsigned(out.size()),base,s,result,value});};
 for(auto s:{"0","1","4294967294","4294967295","4294967296","4294967297","8589934591","18446744073709551615","18446744073709551616"}){
  std::string text=s;int result=text.size()>10 || (text.size()==10 && text>"4294967295")?-34:0;unsigned value=result?0x13579bdfu:unsigned(std::stoull(text));add(10,text,result,value);add(10,std::string(255-text.size(),'0')+text,result,value);add(10,"+"+text+"\n",result,value);
 }
 add(0,"0xffffffff",0,0xffffffffu);add(0,"0x100000000",-34,0x13579bdfu);add(0,"+0x100000001\n",-34,0x13579bdfu);add(16,"ffffffff",0,0xffffffffu);add(16,"100000000",-34,0x13579bdfu);add(8,"37777777777",0,0xffffffffu);add(8,"40000000000",-34,0x13579bdfu);add(2,std::string(32,'1'),0,0xffffffffu);add(2,"1"+std::string(32,'0'),-34,0x13579bdfu);
 for(auto s:{"","+","-1","123x","4294967296x","1\n\n","0x"," 1"})add(0,s,-22,0x13579bdfu);
 return out;
}
