// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include "frame_probe.h"
#define NOINLINE __attribute__((noinline))
#define SEC(name) __attribute__((section(name),used))
NOINLINE unsigned long return_bits(unsigned long seed)
{
 __asm__ volatile(""::"r"(seed):"memory");
 return (unsigned long)__builtin_return_address(0)^seed;
}
NOINLINE unsigned long frame_bits(unsigned long seed)
{
 unsigned long address=(unsigned long)__builtin_frame_address(0);
 __asm__ volatile(""::"r"(seed):"memory");
 return address^seed;
}
NOINLINE unsigned long same_site(unsigned long seed)
{
 unsigned long address=return_bits(seed)^seed;
 __asm__ volatile(""::"r"(address):"memory");
 return address;
}
SEC("syscall") int frame_probe(struct frame_context *s)
{
 unsigned long frame=(unsigned long)__builtin_frame_address(0);
 unsigned long nested=frame_bits(s->seed)^s->seed;
 unsigned long first=return_bits(s->seed)^s->seed;
 unsigned long second=return_bits(s->seed^0x155)^(s->seed^0x155);
 unsigned long repeat1=same_site(s->seed),repeat2=same_site(s->seed^0x155);
 s->observations[0]=!!first;
 s->observations[1]=first!=second;
 s->observations[2]=repeat1==repeat2;
 s->observations[3]=!!frame&&!!nested&&!(frame&7)&&!(nested&7)&&nested<frame;
 s->observations[4]=s->seed*0x9e3779b9UL;
 return 0;
}
#ifndef FRAME_NATIVE
char _license[] SEC("license")="GPL";
#endif
