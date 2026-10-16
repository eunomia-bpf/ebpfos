// SPDX-License-Identifier: GPL-2.0-only
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t root_baseline(bool,uint64_t,uint64_t,uint64_t *);
extern uint64_t root_witness(bool,uint64_t,uint64_t,uint64_t *);
uint64_t native_hop(uint64_t value,uint64_t *state) {
  *state=(*state^value)*UINT64_C(0x9e3779b97f4a7c15)+17;
  return *state+(value>>11);
}
int main(void) {
  uint64_t seed=13,pairs=0;
  for(unsigned i=0;i<100000;++i) {
    seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
    for(unsigned arm=0;arm!=2;++arm) {
      uint64_t x=seed,y=seed;
      uint64_t a=root_baseline(arm,seed,~seed,&x);
      uint64_t b=root_witness(arm,seed,~seed,&y);
      if(a!=b || x!=y)return 1;
      ++pairs;
    }
  }
  printf("NATIVE_CALL_WITNESS pairs=%llu differences=0\n",(unsigned long long)pairs);
  return 0;
}
