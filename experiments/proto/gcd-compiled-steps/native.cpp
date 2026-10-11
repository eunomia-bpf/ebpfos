// SPDX-License-Identifier: GPL-2.0-only
// The saved complete Linux function runs in a guest with no loaded BPF program.
#include "cases.h"
#include <cstdio>
extern "C" {int32_t efficient_ffs_key=1;U native_gcd_original(U,U);}
int main(){
 unsigned errors=0,cases=0;
 puts("kind,a,b,key,source,oracle");
 each_input([&](const char *kind,U a,U b){for(int key:{0,1}){
  efficient_ffs_key=key;U source=native_gcd_original(a,b),expected=oracle(a,b);
  errors+=source!=expected;cases++;
  printf("%s,%llu,%llu,%d,%llu,%llu\n",kind,(unsigned long long)a,(unsigned long long)b,key,(unsigned long long)source,(unsigned long long)expected);
 }});
 fprintf(stderr,"native cases=%u errors=%u\n",cases,errors);return errors?1:0;
}
