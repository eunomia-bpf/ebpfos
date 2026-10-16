// SPDX-License-Identifier: GPL-2.0-only
struct input { unsigned long seed,index; };
#ifdef NATIVE
static inline unsigned long count(unsigned long word) {
 unsigned long value; __asm__ volatile("tzcntq %1,%0":"=r"(value):"r"(word):"cc");return value;
}
#else
extern unsigned long count(unsigned long);
#endif
static inline void evaluate(const struct input *p,volatile unsigned long out[16]) {
 unsigned long a=p->seed,b=p->index;
 out[0]=count(a);out[1]=a;
 out[2]=count(a^b);out[3]=a^b;
 out[4]=count(b);out[5]=b;
 out[6]=count(a);out[7]=a+out[6];
 out[8]=count(a & 255);out[9]=a & 255;
 out[10]=count(a | 1);out[11]=a | 1;
 out[12]=count(a & ~b);out[13]=a & ~b;
 out[14]=count(~a);out[15]=~a;
}
#ifdef NATIVE
void native_family(const struct input *p,unsigned long out[16]) {evaluate(p,out);}
#else
volatile unsigned long results[16];
__attribute__((section("syscall"),used)) int entry(const struct input *p) {evaluate(p,results);return 0;}
char _license[] __attribute__((section("license"),used))="GPL";
#endif
