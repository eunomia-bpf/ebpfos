// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 offset,U64 flags,U64 value){
 U64 n=storage.control[5]++;
 if(n<TRACE_EVENTS){storage.trace[n][0]=offset;storage.trace[n][1]=flags;storage.trace[n][2]=value;}
 else storage.control[4]++;
}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer){
 U64 off=address-ADDRESS_BASE,value=0;
 writer_before((unsigned char *)storage.input,storage.control,off,width);
 if(off==0 && width==4)__builtin_memcpy(&value,storage.input,4);
 else if(width==8 && off<=INPUT_BYTES-8 && !(off&7))__builtin_memcpy(&value,(unsigned char *)storage.input+off,8);
 else storage.control[4]++;
 event(off,(width<<1)|(pointer<<9),value);return value;
}
char ksym_license[] __attribute__((section("license")))="GPL";
