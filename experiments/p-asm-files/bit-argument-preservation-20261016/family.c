// SPDX-License-Identifier: GPL-2.0-only
struct input { unsigned long seed,index; };
#ifdef NATIVE
#define BIT(n,opcode,lock,result) static inline unsigned long bit_##n(volatile unsigned long *p,unsigned long i) { _Bool carry; __asm__ volatile(lock opcode "q %2,%1":"=@ccc"(carry),"+m"(*p):"r"(i):"memory");return result; }
BIT(1,"bt","",carry)
BIT(2,"bts","lock; ",carry)
BIT(3,"btr","lock; ",carry)
BIT(4,"btr","",0)
BIT(5,"bts","",0)
BIT(6,"btr","",carry)
BIT(7,"bts","",carry)
BIT(8,"btc","",carry)
#else
#define BIT(n) extern unsigned long bit_##n(volatile unsigned long *,unsigned long);
BIT(1) BIT(2) BIT(3) BIT(4) BIT(5) BIT(6) BIT(7) BIT(8)
#endif
static inline void evaluate(const struct input *p,volatile unsigned long out[16]) {
 unsigned long index=p->index;
#ifndef UNBOUNDED
 index&=63;
#endif
#define RUN(n) out[2*(n-1)]=p->seed^(n*0x12345UL); unsigned long carry##n=bit_##n(out+2*(n-1),index);out[2*(n-1)+1]=(carry##n^index)+(out[2*(n-1)]>>7);
 RUN(1) RUN(2) RUN(3) RUN(4) RUN(5) RUN(6) RUN(7) RUN(8)
}
#ifdef NATIVE
void native_family(const struct input *p,unsigned long out[16]) {evaluate(p,out);}
#else
volatile unsigned long results[16];
__attribute__((section("syscall"),used)) int entry(const struct input *p) { evaluate(p,results);return 0; }
char _license[] __attribute__((section("license"),used))="GPL";
#endif
