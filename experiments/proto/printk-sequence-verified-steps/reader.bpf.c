// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 base=storage.frame[1],offset=address-base,value=0;
 producer_event(&storage,offset,width);
 if(width==1) {if(read_kernel(&value,1,(void *)address))storage.control[9]++;}
 else if(width==4) {if(read_kernel(&value,4,(void *)address))storage.control[9]++;}
 else if(width==8) {if(read_kernel(&value,8,(void *)address))storage.control[9]++;}
 else storage.control[9]++;
 U64 count=storage.control[10]++;
 if(count<TRACE_EVENTS){storage.trace[count][0]=offset;storage.trace[count][1]=(width<<1)|pointer;storage.trace[count][2]=pointer ? value-base : value;}
 return value;
}
char sequence_license[] __attribute__((section("license")))="GPL";
