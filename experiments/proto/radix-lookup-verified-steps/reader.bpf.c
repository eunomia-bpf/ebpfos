// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-storage.frame[0],value=0;producer_event(&storage,offset,width);
 if(width==1){if(read_kernel(&value,1,(void *)address))storage.control[0]++;}
 else if(width==8){if(read_kernel(&value,8,(void *)address))storage.control[0]++;}
 else storage.control[0]++;
 trace_event(&storage,offset,(width<<1)|pointer,pointer ? normalize(&storage,value) : value);return value;
}
__attribute__((noinline)) void probe_write(U64 value,U64 output) {
 trace_event(&storage,output,0x111,normalize(&storage,value));
}
char radix_license[] __attribute__((section("license")))="GPL";
