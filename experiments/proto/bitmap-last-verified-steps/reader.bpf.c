// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-ADDRESS_BASE,index=offset>>3,value=0;
 // Keep the checked index as the map-address operand; the earlier adapter
 // checked the original byte displacement and lost that relation after >>3.
 asm volatile("" : "+r"(index));
 if(width==8 && !pointer && !(offset&7) && index<INPUT_WORDS)
  value=storage.input[index];
 else storage.control[0]++;
 U64 n=storage.control[1]++;
 if(n<TRACE_EVENTS){storage.trace[n][0]=index;storage.trace[n][1]=value;}
 else storage.control[0]++;
 return value;
}
char bitmap_last_license[] __attribute__((section("license")))="GPL";
