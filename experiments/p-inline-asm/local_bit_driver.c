/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
unsigned long words[9] SEC(".bss.words");
struct __attribute__((packed,aligned(8))) packed_words {
 unsigned char before;unsigned long value[9];unsigned char after[7];
};
struct packed_words unaligned SEC(".bss.unaligned");

/* Shared storage, no source alignment access in this helper. Register bit
 * offsets span words; immediate 255 wraps within the base word. */
static __attribute__((noinline)) unsigned update(unsigned long *memory,long index,
                                            unsigned clear) {
#ifdef LOCAL_BITS_CARRY_DRIVER
 unsigned cf,ncf,result;
 if(clear)asm volatile("btrq %3,%2" : "=@ccc"(cf),"=@ccnc"(ncf) : "m"(*memory),"r"(index) : "memory");
#ifdef LOCAL_BITS_TOGGLE_DRIVER
 else asm("btcq %3,%2" : "=@ccc"(cf),"=@ccnc"(ncf) : "m"(*memory),"r"(index) : "memory");
#else
 else asm("btsq %3,%2" : "=@ccc"(cf),"=@ccnc"(ncf) : "m"(*memory),"r"(index) : "memory");
#endif
 result=cf|(ncf<<1);
 asm volatile("btsq $255,%2" : "=@ccc"(cf),"=@ccnc"(ncf),"+m"(*memory));
 result|=(cf|(ncf<<1))<<2;
#ifdef LOCAL_BITS_TOGGLE_DRIVER
 asm volatile("btcq $255,%2" : "=@ccc"(cf),"=@ccnc"(ncf),"+m"(*memory));
#else
 asm volatile("btrq $255,%2" : "=@ccc"(cf),"=@ccnc"(ncf),"+m"(*memory));
#endif
 result|=(cf|(ncf<<1))<<4;
#else
 if(clear)asm volatile("btrq %1,%0" : "+m"(*memory) : "r"(index) : "memory");
 else asm volatile("btsq %1,%0" : "+m"(*memory) : "r"(index) : "memory");
 asm volatile("btsq $255,%0" : "+m"(*memory));
 asm volatile("btrq $255,%0" : "+m"(*memory));
 unsigned result=0;
#endif
 asm volatile("btsq $31,%0" : "+m"(*memory) : : "memory");
#ifdef LOCAL_BITS_TOGGLE_DRIVER
 asm volatile("btcq $31,%0" : "+m"(*memory));
#endif
 return result;
}
#ifdef LOCAL_BITS_BOUNDS_DRIVER
unsigned long too_short SEC(".bss.too_short");
SEC("syscall") int write_closure_driver(const struct request *request) {
#ifdef LOCAL_BITS_CARRY_DRIVER
#ifdef LOCAL_BITS_TOGGLE_DRIVER
 unsigned old;asm volatile("btcq %2,%1" : "=@ccc"(old) : "m"(too_short),"r"(256UL) : "memory");return old;
#else
 unsigned old;asm volatile("btrq %2,%1" : "=@ccc"(old) : "m"(too_short),"r"(256UL) : "memory");return old;
#endif
#else
 asm volatile("btrq %1,%0" : "+m"(too_short) : "r"(256UL));return 0;
#endif
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,clear=request->function&1,base=4+(seed&1);
 unsigned packed=(seed>>6)&1;
 unsigned long expected[9];
 _Pragma("unroll")
 for(unsigned i=0;i<9;++i) {
  words[i]=unaligned.value[i]=expected[i]=((seed+i)*0x9e3779b97f4a7c15UL)^(clear*0x7853129UL);
 }
 unaligned.before=0x57;
 _Pragma("unroll")
 for(unsigned i=0;i<7;++i)unaligned.after[i]=0xa9;
 long index;
 switch((seed/64)&7) {
 case 0:index=(long)(seed&63)-256;break;
 case 1:index=(long)(seed&63)-192;break;
 case 2:index=(long)(seed&63)-128;break;
 case 3:index=(long)(seed&63)-64;break;
 case 4:index=seed&63;break;
 case 5:index=(seed&63)+64;break;
 case 6:index=(seed&63)+128;break;
 default:index=(seed&63)+192;break;
 }
 unsigned target=base+(index>>6),bit=(unsigned)index&63;
 unsigned long mask=1UL<<bit;
 unsigned carry=(expected[target]>>bit)&1;
 unsigned expected_flags=carry|((carry^1)<<1);
 if(clear)expected[target]&=~mask;
#ifdef LOCAL_BITS_TOGGLE_DRIVER
 else expected[target]^=mask;
#else
 else expected[target]|=mask;
#endif
 carry=expected[base]>>63;
 expected_flags|=(carry|((carry^1)<<1))<<2;
 expected_flags|=1<<4;
 expected[base]=(expected[base]&~(1UL<<63))|(1UL<<31);
#ifdef LOCAL_BITS_TOGGLE_DRIVER
 expected[base]^=1UL<<31;
#endif
 unsigned flags=update(packed?&unaligned.value[base]:&words[base],index,clear);
 unsigned untouched=unaligned.before!=0x57;unsigned long digest=0;
 _Pragma("unroll")
 for(unsigned i=0;i<7;++i)untouched|=unaligned.after[i]!=0xa9;
 _Pragma("unroll")
 for(unsigned i=0;i<9;++i) {
  unsigned long observed=packed?unaligned.value[i]:words[i];
  unsigned long other=packed?words[i]:unaligned.value[i];
  unsigned long initial=((seed+i)*0x9e3779b97f4a7c15UL)^(clear*0x7853129UL);
  untouched|=observed!=expected[i] || other!=initial;
  digest^=observed*(i*17+1);
 }
#ifdef LOCAL_BITS_CARRY_DRIVER
 untouched|=flags!=expected_flags;
#endif
 closure_answer.result=flags;closure_answer.untouched=untouched;
 closure_answer.values[0]=index;closure_answer.values[1]=digest;
 closure_answer.values[2]=packed?unaligned.value[base]:words[base];
 closure_answer.values[3]=packed?unaligned.value[target]:words[target];
 return 0;
}
#endif
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
      closure_answer.result,closure_answer.untouched,closure_answer.values[0],
      closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
