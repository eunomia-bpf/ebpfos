// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 off,U64 flags,U64 value){U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer){U64 off=address-ADDRESS_BASE,value=0;(void)pointer;if(off<=sizeof(storage.input)-4 && !(off&3) && width==4)value=storage.input[off/4];else storage.control[0]++;event(off,width<<1,value);return value;}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value,U64 pointer){U64 off=address-ADDRESS_BASE;(void)pointer;if(off<=sizeof(storage.input)-4 && !(off&3) && width==4)storage.input[off/4]=value;else storage.control[0]++;event(off,(width<<1)|256,value);}
char chacha_license[] __attribute__((section("license")))="GPL";
