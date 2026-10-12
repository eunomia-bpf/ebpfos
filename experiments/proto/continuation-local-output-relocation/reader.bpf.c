// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
#define SEC(s) __attribute__((section(s),used))
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
U64 probe_read(U64 address){unsigned char byte=0;U64 index=address-storage.frame[1];if(index>=INPUT_BYTES || read_kernel(&byte,1,(void *)address)){storage.controls[0]++;return 0;}U64 n=storage.controls[1]++;if(n>=TRACE_EVENTS){storage.controls[0]++;return 0;}storage.trace[n]=(index<<8)|byte;storage.controls[2]++;return byte;}
U64 probe_store(struct Output *out,U64 value,U64 kind){U64 selector=storage.controls[6];if(!out || kind>1 || selector>1){storage.controls[0]++;return 0;}U64 observed=out->value,n=storage.store_count++;if(n>=STORE_EVENTS){storage.controls[0]++;return 0;}storage.store_events[n][0]=kind;storage.store_events[n][1]=value;storage.store_events[n][2]=observed;storage.store_events[n][3]=storage.controls[2];storage.store_events[n][4]=storage.frame[selector*64+7];storage.store_events[n][5]=storage.frame[7];if(observed!=value)storage.controls[0]++;return 1;}
U64 probe_call(U64 input,U64 base,U64 limit){U64 n=storage.call_count++;if(n>=8){storage.controls[0]++;return 0;}storage.call_events[n][0]=input-storage.frame[1];storage.call_events[n][1]=base;storage.call_events[n][2]=limit;return 1;}
U64 probe_local_load(U64 value){U64 n=storage.local_load_count++;if(n>=8){storage.controls[0]++;return 0;}storage.local_loads[n][0]=value;storage.local_loads[n][1]=storage.controls[2];return value;}
char parser_license[] SEC("license")="GPL";
