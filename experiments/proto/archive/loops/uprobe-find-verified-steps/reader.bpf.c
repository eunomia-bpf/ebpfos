// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 offset,U64 flags,U64 value) {
 U64 n=storage.control[13]++;
 if(n<TRACE_EVENTS){storage.trace[n][0]=offset;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[12]++;
}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-ADDRESS_BASE,value=0;writer_before(&storage,offset,width);
 if(width==8 && offset<=sizeof(storage.input)-8 && !(offset&7))value=storage.input[offset/8];
 else if(width==4 && offset<=sizeof(storage.input)-4 && !(offset&3))value=(U32)(storage.input[offset/8]>>(32*((offset&4)!=0)));
 else storage.control[12]++;
 event(offset,(width<<1)|(pointer?512:0),value);writer_after(&storage,offset,width);return value;
}
char uprobe_license[] __attribute__((section("license")))="GPL";
