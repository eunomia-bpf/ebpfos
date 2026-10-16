// SPDX-License-Identifier: GPL-2.0-only
struct input { signed char byte; unsigned char pad; short half; int word; };
static inline void evaluate(const struct input *p,volatile long out[3]) {
 out[0]=p->byte;out[1]=p->half;out[2]=p->word;
}
#ifdef NATIVE
void native_family(const struct input *p,long out[3]) {evaluate(p,out);}
#else
volatile long results[3];
__attribute__((section("syscall"),used)) int entry(const struct input *p) {
 #ifdef BAD_POINTER
 results[0]=*(const volatile short *)(unsigned long)(unsigned int)p->word;
 #else
 evaluate(p,results);
 #endif
 return 0;
}
char _license[] __attribute__((section("license"),used))="GPL";
#endif
