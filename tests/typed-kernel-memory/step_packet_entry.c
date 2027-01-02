// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
struct input { uint32_t n, reserved; uint64_t seed,result,calls,prefix,left,right; };
struct input step_packet_input;
uint64_t packet_calls;
__attribute__((noinline)) uint64_t seven_values(uint64_t a,uint64_t b,uint64_t c,
    uint64_t d,uint64_t e,uint64_t f,uint64_t g) {
 ++packet_calls;
 return (a*37+b*19+c*13+d*11+e*7+f*5+g*3) ^ (b>>17);
}
__attribute__((noinline)) uint64_t packet_loop(uint32_t n,uint64_t seed) {
 uint64_t sum=seed;
 for(uint32_t i=0;i<n;++i)
  sum+=seven_values(i,seed,i^seed,i+7,seed>>3,i*11,seed^0x9e3779b97f4a7c15ULL);
 return sum;
}
#ifdef STEP_PACKET_NESTED
__attribute__((noinline)) uint64_t nested_packet_loop(uint32_t n,uint64_t seed) {
 uint64_t sum=seed;
 for(uint32_t i=0;i<n;++i)sum+=packet_loop(1,seed^i);
 return sum;
}
#define run_packet_loop nested_packet_loop
#else
#define run_packet_loop packet_loop
#endif
__attribute__((noinline)) void compare_complete(struct input *p) {
 if(!p)return;
 ++p->prefix;packet_calls=0;
 p->result=run_packet_loop(p->n,p->seed);p->calls=packet_calls;
}
int __attribute__((section("syscall"))) step_packet_entry(void *unused) {
 compare_complete(&step_packet_input);return 0;
}
char step_packet_license[] __attribute__((section("license")))="GPL";
