// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <cstdint>
#include <initializer_list>
struct Counts {uint64_t digits[3]={},overflow_estimates=0,stop_on_carry=0;};
static unsigned digit(unsigned high,unsigned low,unsigned v1,unsigned v0,
 unsigned bits,Counts &counts,unsigned corrections=2) {
 unsigned B=1U<<bits,q=high/v1,r=high-q*v1,used=0;
 if(q>=B)++counts.overflow_estimates;
 if(q>=B || q*v0>(r<<bits)+low){--q;r+=v1;++used;
  if(r>=B)++counts.stop_on_carry;
  if(corrections==2 && r<B && (q>=B || q*v0>(r<<bits)+low)){--q;++used;}
 }
 ++counts.digits[used];return q;
}
static unsigned divide(unsigned high,unsigned low,unsigned d,unsigned bits,
 Counts &counts,unsigned corrections=2) {
 unsigned B=1U<<bits,mask=B-1,word=B*B-1,v=d,s=0;
 while(v<B*B/2){v<<=1;++s;}
 unsigned upper=(high<<s)|(s?low>>(2*bits-s):0),lower=(low<<s)&word;
 unsigned v1=v>>bits,v0=v&mask,a1=lower>>bits,a0=lower&mask;
 unsigned q1=digit(upper,a1,v1,v0,bits,counts,corrections);
 unsigned middle=((upper<<bits)+a1-q1*v)&word;
 unsigned q0=digit(middle,a0,v1,v0,bits,counts,corrections);
 return ((q1<<bits)|q0)&word;
}
int main(){puts("digit_bits,cases,mismatches,one_correction_counterexamples,zero_corrections,one_correction,two_corrections,overflow_estimates,carry_stops");
 for(unsigned bits:{2U,3U,4U}) {
  unsigned B=1U<<bits,W=B*B;uint64_t cases=0,bad=0,one_bad=0;Counts counts;
  for(unsigned d=B;d<W;++d)for(unsigned h=0;h<d;++h)for(unsigned l=0;l<W;++l){
   unsigned expected=(h*W+l)/d,got=divide(h,l,d,bits,counts);Counts ignored;
   unsigned one=divide(h,l,d,bits,ignored,1);++cases;bad+=got!=expected;one_bad+=one!=expected;
  }
  printf("%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",bits,(unsigned long long)cases,(unsigned long long)bad,(unsigned long long)one_bad,(unsigned long long)counts.digits[0],(unsigned long long)counts.digits[1],(unsigned long long)counts.digits[2],(unsigned long long)counts.overflow_estimates,(unsigned long long)counts.stop_on_carry);
  if(bad||!counts.digits[2]||!one_bad)return 1;
 }
}
