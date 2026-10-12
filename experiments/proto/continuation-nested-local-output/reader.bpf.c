// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
#define SEC(s) __attribute__((section(s),used))
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
U64 probe_read(U64 address){
 unsigned char byte=0;U64 index=address-storage.frame[1];if(index>=INPUT_BYTES || read_kernel(&byte,1,(void *)address)){storage.controls[0]++;return 0;}
 U64 n=storage.controls[1]++;if(n>=TRACE_EVENTS){storage.controls[0]++;return 0;}storage.trace[n]=(index<<8)|byte;storage.controls[2]++;return byte;
}
static U64 store_event(U64 observed,U64 value,U64 kind,U64 width){
 U64 n=storage.store_count++;if(n>=STORE_EVENTS){storage.controls[0]++;return 0;}
 storage.store_events[n][0]=kind;storage.store_events[n][1]=width;storage.store_events[n][2]=value;storage.store_events[n][3]=observed;storage.store_events[n][4]=storage.controls[2];if(observed!=value)storage.controls[0]++;return 1;
}
U64 probe_store64(struct Word *out,U64 value,U64 kind){if(!out || kind>1){storage.controls[0]++;return 0;}return store_event(out->value,value,kind,64);}
U64 probe_store32(unsigned *out,U64 value,U64 kind){if(!out || kind!=2){storage.controls[0]++;return 0;}return store_event(*out,value,kind,32);}
U64 probe_call(U64 level,U64 input,U64 base,U64 limit){U64 n=storage.call_count++;if(n>=8){storage.controls[0]++;return 0;}storage.call_events[n][0]=level;storage.call_events[n][1]=input-storage.frame[1];storage.call_events[n][2]=base;storage.call_events[n][3]=limit;return 1;}
U64 probe_local_load(U64 value,U64 level){U64 n=storage.load_count++;if(n>=8){storage.controls[0]++;return 0;}storage.load_events[n][0]=level;storage.load_events[n][1]=value;storage.load_events[n][2]=storage.controls[2];return value;}
char parser_license[] SEC("license")="GPL";
