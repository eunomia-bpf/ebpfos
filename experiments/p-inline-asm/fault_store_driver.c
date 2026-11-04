/* SPDX-License-Identifier: GPL-2.0-only */
/* One MOV load/store family with preserved carry and register aliases. */
#if defined(NATIVE_ORACLE) && !defined(__KERNEL__)
#include <stdint.h>
#include <stdio.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
/* Normal-memory instruction oracle; no userspace exception dispatch is claimed. */
#define _ASM_EXTABLE_TYPE(from,to,kind) ""
#define SEC(name)
#else
#include <linux/types.h>
#include <asm/asm.h>
#ifdef NATIVE_ORACLE
#include <linux/init.h>
#include <linux/printk.h>
#define SEC(name)
static bool native_enabled;
static int __init enable_native(char *unused) { native_enabled=true; return 1; }
__setup("fault_store_native",enable_native);
#else
#define SEC(name) __attribute__((section(name),used))
#endif
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static unsigned char bytes[32] SEC(".bss.bytes");

#define STORE(type, suffix, part, kind) do { \
 unsigned char carry; \
 asm goto volatile("stc\n1:mov" suffix " %3,%" part "2\n" \
                   "2:mov" suffix " %" part "2,%1\n" \
                   _ASM_EXTABLE_TYPE(1b, %l5, 3) \
                   _ASM_EXTABLE_TYPE(2b, %l5, kind) \
                   : "=@ccc"(carry), "=m"(*(type *)(bytes+8+offset)), "+r"(value) \
                   : "m"(*(type *)(bytes+offset)) : "memory" : failed); \
 result=carry; \
} while (0)
#define STREAM(type, part, kind) do { \
 unsigned char carry; \
 asm goto volatile("stc\n1:movnti %" part "2,%1\nsfence\n" \
                   _ASM_EXTABLE_TYPE(1b, %l3, kind) \
                   : "=@ccc"(carry), "=m"(*(type *)(bytes+8+offset)) \
                   : "r"(value) : "memory" : failed); \
 result=carry; \
} while (0)
#define IMMEDIATE_STORE(type, suffix, positive, negative, kind) do { \
 unsigned char carry; \
 if (seed&1) \
  asm goto volatile("stc\n1:mov" suffix " %2,%1\n" \
                    _ASM_EXTABLE_TYPE(1b, %l3, kind) \
                    : "=@ccc"(carry), "=m"(*(type *)(bytes+8+offset)) \
                    : "i"(negative) : "memory" : failed); \
 else \
  asm goto volatile("stc\n1:mov" suffix " %2,%1\n" \
                    _ASM_EXTABLE_TYPE(1b, %l3, kind) \
                    : "=@ccc"(carry), "=m"(*(type *)(bytes+8+offset)) \
                    : "i"(positive) : "memory" : failed); \
 result=carry; \
} while (0)
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511,offset=seed&7;
 unsigned long value=0xffffffffffffffffUL^(seed*0x9e3779b97f4a7c15UL);
 unsigned long hash=0,sum=0;
 int result=0;
 for (unsigned i=0;i<32;i++) bytes[i]=(seed*17+i*29)^0xa5;
#ifdef IMMEDIATE_STORES
 switch ((request->function&1)*4+(seed>>7)) {
 case 0: IMMEDIATE_STORE(u8,"b",127,-128,1);break;
 case 1: IMMEDIATE_STORE(u16,"w",32767,-32768,1);break;
 case 2: IMMEDIATE_STORE(u32,"l",2147483647,(-2147483647-1),1);break;
 case 3: IMMEDIATE_STORE(u64,"q",2147483647,(-2147483647-1),1);break;
 case 4: IMMEDIATE_STORE(u8,"b",127,-128,3);break;
 case 5: IMMEDIATE_STORE(u16,"w",32767,-32768,3);break;
 case 6: IMMEDIATE_STORE(u32,"l",2147483647,(-2147483647-1),3);break;
 case 7: IMMEDIATE_STORE(u64,"q",2147483647,(-2147483647-1),3);break;
 }
#elif defined(STREAMING_STORES)
 switch ((request->function&1)*2+(seed>>8)) {
 case 0: STREAM(u32,"k",1);break;
 case 1: STREAM(u64,"q",1);break;
 case 2: STREAM(u32,"k",3);break;
 case 3: STREAM(u64,"q",3);break;
 }
#else
 switch ((request->function&1)*4+(seed>>7)) {
 case 0: STORE(u8,"b","b",1);break;
 case 1: STORE(u16,"w","w",1);break;
 case 2: STORE(u32,"l","k",1);break;
 case 3: STORE(u64,"q","q",1);break;
 case 4: STORE(u8,"b","b",3);break;
 case 5: STORE(u16,"w","w",3);break;
 case 6: STORE(u32,"l","k",3);break;
 case 7: STORE(u64,"q","q",3);break;
 }
#endif
 goto finish;
failed: result=-14;
finish:
 for (unsigned i=0;i<32;i++) { hash=(hash<<5)^bytes[i]^(hash>>59);sum+=bytes[i]*(i+1); }
 closure_answer.result=result;closure_answer.untouched=0;
#ifdef IMMEDIATE_STORES
 unsigned width=8U<<((seed>>7)&3),immediate_bits=width==64?32:width;
 unsigned long expected=(1UL<<(immediate_bits-1))-1;
 if (seed&1) expected=width==64?0xffffffff80000000UL:1UL<<(width-1);
 for (unsigned i=0;i<32;i++) {
  int delta=(int)i-(int)(8+offset);
  unsigned mask=~(delta>>31)&((delta-(int)(width/8))>>31);
  unsigned char original=(seed*17+i*29)^0xa5;
  unsigned char stored=expected>>((8*(i-8-offset))&63);
  unsigned char wanted=(original&~mask)|(stored&mask);
  closure_answer.untouched|=bytes[i]!=wanted;
 }
#endif
 closure_answer.values[0]=hash;closure_answer.values[1]=sum;
 closure_answer.values[2]=value;closure_answer.values[3]=offset;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#elif !defined(__KERNEL__)
int main(void)
{
 for (unsigned function=0;function<2;function++) for (unsigned seed=0;seed<512;seed++) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#else
static int __init fault_store_oracle(void)
{
 if (!native_enabled) return 0;
 for (unsigned function=0;function<2;function++) for (unsigned seed=0;seed<512;seed++) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_info("STORE_CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
late_initcall(fault_store_oracle);
#endif
