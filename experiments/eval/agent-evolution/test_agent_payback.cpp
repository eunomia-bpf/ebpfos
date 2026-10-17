// SPDX-License-Identifier: GPL-2.0-only
#include "agent_payback.h"
#include <assert.h>
#include <stdio.h>
int main(){
 struct Case{const char*name;uint64_t cost,saving,units,remaining;bool expected;};
 Case cases[]={
  {"observed-forward1-short",5321460887ULL,48795508,32768,65536,false},
  {"observed-forward1-before-payback",5321460887ULL,48795508,32768,3573559,false},
  {"observed-forward1-at-payback",5321460887ULL,48795508,32768,3573560,true},
  {"no-observed-gain",6263552554ULL,0,32768,UINT64_MAX,false},
  {"no-measured-units",1,10,0,100,false},
  {"strict-equality",10,10,1,1,false},
  {"overflow-equality",UINT64_MAX,UINT64_MAX,UINT64_MAX,UINT64_MAX,false},
  {"overflow-positive",UINT64_MAX-1,UINT64_MAX,UINT64_MAX,UINT64_MAX,true},
  {"overflow-negative",UINT64_MAX,UINT64_MAX-1,UINT64_MAX,UINT64_MAX,false},
 };
 puts("control,expected,actual,passed");
 for(auto c:cases){bool actual=agent_cost_fits(c.cost,c.saving,c.units,c.remaining);printf("%s,%d,%d,%d\n",c.name,c.expected,actual,actual==c.expected);assert(actual==c.expected);}
}
