// SPDX-License-Identifier: GPL-2.0-only
#include "scan.h"
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
extern "C" unsigned long long saved_strcspn(const unsigned long long *tail);
struct measured { int answer; unsigned calls,pending,actions,inner_cuts; };
static measured run(const std::string &s,const std::string &r,unsigned budget,int wrong) {
 cursor c={};measured m={-1,0,0,0,0};
 while(m.answer==-1 && m.calls<200000) {
  ++m.calls;
  for(unsigned n=0;n<budget && m.answer==-1;++n) {
   ++m.actions;m.answer=action(&c,(const unsigned char*)s.c_str(),
       (const unsigned char*)r.c_str(),512,wrong==2);
  }
  if(m.answer==-1) {
   ++m.pending;if(c.phase==INNER && c.reject)++m.inner_cuts;
   // Relocate all scalar state at every return; the buffers stay allocated.
   cursor next;memcpy(&next,&c,sizeof(c));memset(&c,0,sizeof(c));c=next;
   if(wrong==1 && c.phase==INNER)c.reject=0;
   // A repeated complete state cannot progress on these immutable inputs.
   if(wrong==1 && c.phase==INNER && budget<=r.size() && m.calls>2) {
    // Confirm an actual cycle with one more complete quantum, not a time cap.
    cursor before=c,after=c;int result=-1;
    for(unsigned n=0;n<budget && result==-1;++n)
     result=action(&after,(const unsigned char*)s.c_str(),(const unsigned char*)r.c_str(),512,0);
    if(result==-1 && after.phase==INNER)after.reject=0;
    if(result==-1 && memcmp(&before,&after,sizeof(before))==0){m.answer=-3;break;}
   }
  }
 }
 if(m.answer==-1)m.answer=-4;
 return m;
}
static unsigned oracle(const std::string &s,const std::string &r) {
 bool set[256]={};for(unsigned char b:r)set[b]=true;
 unsigned i=0;while(i<s.size() && !set[(unsigned char)s[i]])++i;return i;
}
int main() {
 std::vector<std::string> inputs={""};
 for(unsigned len=1,power=3;len<=3;++len,power*=3)
  for(unsigned code=0;code<power;++code){unsigned x=code;std::string s;
   for(unsigned j=0;j<len;++j){s.push_back('a'+x%3);x/=3;}inputs.push_back(s);}
 inputs.push_back(std::string(17,'d'));inputs.push_back(std::string(65,'d'));
 inputs.push_back(std::string(257,'d'));inputs.push_back(std::string(256,'d')+'a');
 inputs.push_back(std::string(1,(char)0x80)+std::string(1,(char)0xff)+'a');
 inputs.push_back(std::string(64,'a')+'b');
 printf("s,r,budget,s_len,r_len,answer,ir_answer,oracle,calls,pending,actions,inner_cuts,reset_answer,reset_cycle,retain_inner_answer,correct\n");
 unsigned bad=0,rows=0,reset_bad=0,skip_bad=0;unsigned long long pending=0;
 for(unsigned i=0;i<inputs.size();++i)for(unsigned j=0;j<inputs.size();++j) {
  const auto &s=inputs[i],&r=inputs[j];
  unsigned long long tail[]={(uintptr_t)s.c_str(),(uintptr_t)r.c_str()};
  auto native=saved_strcspn(tail);auto want=oracle(s,r);
  for(unsigned budget:{1,4,16}) {
   auto m=run(s,r,budget,0),reset=run(s,r,budget,1),skip=run(s,r,budget,2);
   bool ok=m.answer==(int)want && native==want;
   bad+=!ok;reset_bad+=reset.answer!=(int)want;skip_bad+=skip.answer!=(int)want;
   pending+=m.pending;++rows;
   printf("%u,%u,%u,%zu,%zu,%d,%llu,%u,%u,%u,%u,%u,%d,%d,%d,%d\n",i,j,budget,s.size(),r.size(),m.answer,native,want,m.calls,m.pending,m.actions,m.inner_cuts,reset.answer,reset.answer==-3,skip.answer,ok);
  }
 }
 fprintf(stderr,"rows=%u bad=%u reset_bad=%u retain_inner_bad=%u pending=%llu cursor_bytes=%zu strings=%zu\n",rows,bad,reset_bad,skip_bad,pending,sizeof(cursor),inputs.size());
 return bad?1:0;
}
