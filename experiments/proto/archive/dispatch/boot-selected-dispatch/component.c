// SPDX-License-Identifier: GPL-2.0-only
#include "functions.h"
struct State state;
#define ENTRY(NAME,BODY) __attribute__((section("raw_tp/sys_enter"))) int NAME(void *ctx){if(((unsigned long *)ctx)[1]!=39)return 0;unsigned selector=state.selector;unsigned long long sum=0; _Pragma("clang loop unroll(disable)") for(unsigned i=0;i<4096;i++){BODY} state.result=sum;return 0;}
#define DIRECT(N) ENTRY(direct_##N,sum+=target_##N(i);(void)selector;)
DIRECT(0) DIRECT(1) DIRECT(2) DIRECT(3) DIRECT(4) DIRECT(5) DIRECT(6) DIRECT(7)
#define SWITCH(N) ENTRY(switch_##N,sum+=dispatch_##N(i,selector);)
SWITCH(2) SWITCH(3) SWITCH(4) SWITCH(5) SWITCH(6) SWITCH(7) SWITCH(8)
char dispatch_license[] __attribute__((section("license")))="GPL";
