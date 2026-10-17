// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 off,U64 flags,U64 value){U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer){U64 off=address-ADDRESS_BASE,value=0;if(width==1 && off<INPUT_BYTES)value=storage.input[off];else if(width==2 && off<=INPUT_BYTES-2 && !(off&1)){unsigned short v;__builtin_memcpy(&v,storage.input+off,2);value=v;}else if(width==4 && off<=INPUT_BYTES-4 && !(off&3)){unsigned v;__builtin_memcpy(&v,storage.input+off,4);value=v;}else if(width==8 && off<=INPUT_BYTES-8 && !(off&7))__builtin_memcpy(&value,storage.input+off,8);else storage.control[0]++;event(off,(width<<1)|(pointer<<9),value);return value;}
__attribute__((noinline)) void write_byte(U64 index,U64 value){if(index<OUTPUT_BYTES)storage.input[OUTPUT_OFFSET+index]=value;else storage.control[0]++;}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value,U64 pointer){U64 off=address-ADDRESS_BASE,index=address-(ADDRESS_BASE+OUTPUT_OFFSET);if(width==1 && pointer==0)write_byte(index,value);else storage.control[0]++;event(off,(width<<1)|256,value);}
char reference_license[] __attribute__((section("license")))="GPL";
