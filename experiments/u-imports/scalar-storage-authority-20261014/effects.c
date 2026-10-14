// SPDX-License-Identifier: GPL-2.0-only
// Private instruction-family control; none of the three Linux bodies runs.
typedef unsigned long u64;
typedef unsigned int u32;
struct record {
  union {u64 all;struct {u32 lo,hi;} parts;} words;
  struct {unsigned char live:1,mode:2,guard:5;} flags;
  u64 count;
  void *slot;
  u64 tail;
};
#ifndef NATIVE
__attribute__((section("syscall")))
#endif
unsigned scalar_entry(u64 *input) {
  u64 a=input[0],b=input[1],anchor=7;
  struct record value={};
  value.words.all=a;
  *(unsigned char *)&value.flags=(unsigned char)b;
  value.count=b;
  value.slot=&anchor;
  value.tail=~a;
  asm volatile(""::"r"(&value):"memory");
  unsigned char carry;
  asm volatile("lock btsq $20,%1":"=@ccc"(carry),"+m"(value.count)::"memory");
  value.words.parts.hi=(u32)(a^b);
  value.flags.mode=(a>>8)&3;
  __builtin_memset(&value.slot,0,16);
  asm volatile(""::"r"(&value):"memory");
  input[22]=value.words.all;
  input[23]=*(unsigned char *)&value.flags;
  input[24]=value.count;
  input[25]=value.tail | (value.slot!=0);
  return (unsigned)(input[22]^input[23]^input[24]^input[25]^carry);
}
#ifndef NATIVE
char authority_license[] __attribute__((section("license")))="GPL";
#endif
