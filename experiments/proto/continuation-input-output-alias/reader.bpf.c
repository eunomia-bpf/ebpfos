// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) U64 probe_read(U64 address) {
 unsigned char value=0;if(read_kernel(&value,1,(void *)address))storage.controls[0]++;U64 index=address-storage.frame[1],n=storage.controls[1]++;
 if(index>=INPUT_BYTES-INPUT_START)storage.controls[0]++;if(n<TRACE_EVENTS)storage.trace[n]=(index<<8)|value;else storage.controls[0]++;storage.controls[2]++;return value;
}
__attribute__((noinline)) U64 probe_store(struct Output *out,U64 value) {
 if(!out){storage.controls[0]++;return 2;}U64 index=storage.controls[6];if(index>INPUT_WORDS){storage.controls[0]++;return 2;}U64 requested=index==INPUT_WORDS?storage.output.value:storage.input[index].value,n=storage.store_count++,actual=out->value;
 if(actual!=value)storage.controls[0]++;if(n<STORE_EVENTS){storage.store_events[n][0]=value;storage.store_events[n][1]=actual;storage.store_events[n][2]=requested;storage.store_events[n][3]=storage.controls[2];}else storage.controls[0]++;return 1;
}
__attribute__((noinline)) U64 probe_call(U64 input,U64 base,struct Output *out,U64 limit) {
 if(!out){storage.controls[0]++;return 2;}U64 n=storage.call_count++;if(n<8){storage.call_events[n][0]=input-storage.frame[1];storage.call_events[n][1]=base;storage.call_events[n][2]=out->value;storage.call_events[n][3]=limit;}else storage.controls[0]++;return 1;
}
char parser_license[] __attribute__((section("license")))="GPL";
