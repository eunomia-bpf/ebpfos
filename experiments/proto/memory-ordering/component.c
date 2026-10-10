// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
struct cell{volatile unsigned long long value;char pad[56];} __attribute__((aligned(64)));
struct state{struct cell x,y,counter,fence;} shared;
__attribute__((section("socket"),used)) unsigned component(struct __sk_buff *ctx){
 switch(ctx->len){
 case 0:shared.x.value=shared.y.value=0;return 0;
 case 1:shared.x.value=1;asm volatile("":::"memory");return shared.y.value;
 case 2:shared.y.value=1;asm volatile("":::"memory");return shared.x.value;
 case 3:shared.x.value=1;__sync_fetch_and_add(&shared.fence.value,0);return shared.y.value;
 case 4:shared.y.value=1;__sync_fetch_and_add(&shared.fence.value,0);return shared.x.value;
 case 5:__sync_fetch_and_add(&shared.counter.value,1);return 0;
 case 6:shared.counter.value=shared.counter.value+1;return 0;
 case 7:return shared.counter.value;
 case 8:shared.counter.value=0;return 0;
 }
 return 0;
}
__attribute__((section("license"),used)) char component_license[]="GPL";
