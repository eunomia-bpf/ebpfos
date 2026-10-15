// SPDX-License-Identifier: GPL-2.0-only
#include <stdint.h>
__attribute__((noinline,noreturn))static void undefined_end(uint64_t value) {
  __asm__ volatile(""::"r"(value):"memory");__builtin_unreachable();
}
__attribute__((noinline))static uint64_t source_work(uint64_t a,uint64_t b) {
  if(a==0x8000000000000001ULL)undefined_end(a);
  return(a^b)+(a>>13);
}
unsigned scalar_entry(unsigned long *frame) {
  uint64_t a=frame[0],b=frame[1],value=source_work(a,b);
  frame[22]=value;frame[23]=a^0xa5a5a5a5a5a5a5a5ULL;frame[24]=a+b;frame[25]=0;
  return value;
}
