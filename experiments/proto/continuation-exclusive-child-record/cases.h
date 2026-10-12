// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
struct Case {unsigned id,base;std::string input;int result;U64 value;};
inline std::vector<Case> cases(){
 std::vector<Case> out;auto add=[&](unsigned base,std::string s,int result,U64 value){out.push_back({unsigned(out.size()),base,s,result,value});};
 for(auto s:{"0","1","9223372036854775807","9223372036854775808","9223372036854775809","18446744073709551615","18446744073709551616"}){
  std::string text=s;bool fitsUnsigned=text!="18446744073709551616";U64 magnitude=fitsUnsigned?std::stoull(text):0;
  for(bool negative:{false,true})for(unsigned form=0;form<3;form++){
   std::string number=form==1?std::string(255-text.size(),'0')+text:text;if(negative)number="-"+number;else if(form==2)number="+"+number;if(form==2)number+="\n";
   bool valid=fitsUnsigned && magnitude<=(negative?0x8000000000000000ULL:0x7fffffffffffffffULL);add(10,number,valid?0:-34,valid?(negative?U64(0)-magnitude:magnitude):0x2468ace013579bdfULL);
  }
 }
 add(0,"0x7fffffffffffffff",0,0x7fffffffffffffffULL);add(0,"-0x8000000000000000",0,0x8000000000000000ULL);add(0,"+0x8000000000000000\n",-34,0x2468ace013579bdfULL);add(16,"-8000000000000001",-34,0x2468ace013579bdfULL);add(8,"777777777777777777777",0,0x7fffffffffffffffULL);add(8,"-1000000000000000000000",0,0x8000000000000000ULL);add(2,std::string(63,'1'),0,0x7fffffffffffffffULL);add(2,"-1"+std::string(63,'0'),0,0x8000000000000000ULL);
 for(auto s:{"","+","-","123x","-123x","-9223372036854775808x","1\n\n","--1","-+1"," 1","0x","-0x"})add(0,s,-22,0x2468ace013579bdfULL);
 return out;
}
