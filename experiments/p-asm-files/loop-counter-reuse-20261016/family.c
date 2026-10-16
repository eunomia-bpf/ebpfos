// SPDX-License-Identifier: GPL-2.0-only
struct input { unsigned long seed; };
static inline void evaluate(const struct input *p,volatile unsigned long out[16]) {
 unsigned long value=p->seed;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
 for(unsigned long i=0;i<100;++i) {
  value=(value*33)^(i+0x5a);
  out[i&15]=value;
 }
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
 for(unsigned long i=5;i<105;++i) {
  value=(value<<7)^(value>>3)^i;
  out[i&15]^=value;
 }
}
#ifdef NATIVE
void native_family(const struct input *p,unsigned long out[16]) {evaluate(p,out);}
#else
volatile unsigned long results[16];
__attribute__((section("syscall"),used)) int entry(const struct input *p) {
 evaluate(p,results);return 0;
}
char _license[] __attribute__((section("license"),used))="GPL";
#endif
