// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
#define SEC(s) __attribute__((section(s),used))
struct Store storage;
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
U64 probe_read(U64 address){
 U64 which=storage.selected;if(which>1)return 0;struct CallData *c=&storage.call[which];
 unsigned char byte=0;U64 index=address-c->frame[1];if(index>=INPUT_BYTES || read_kernel(&byte,1,(void *)address)){c->controls[0]++;return 0;}
 U64 n=c->controls[1]++;if(n>=TRACE_EVENTS){c->controls[0]++;return 0;}c->trace[n]=(index<<8)|byte;c->controls[2]++;return byte;
}
U64 probe_store(struct Output *out,U64 value,U64 kind){
 U64 which=storage.selected;if(which>1)return 0;struct CallData *c=&storage.call[which];if(!out || kind>1){c->controls[0]++;return 0;}
 U64 observed=out->value,n=c->store_count++;if(n>=STORE_EVENTS){c->controls[0]++;return 0;}
 struct Output *expected=kind?&c->output:(struct Output *)&c->frame[7];
 c->store_events[n][0]=kind;c->store_events[n][1]=value;c->store_events[n][2]=observed;c->store_events[n][3]=c->controls[2];
 c->store_events[n][4]=out==expected;c->store_events[n][5]=storage.call[1-which].frame[7];if(observed!=value)c->controls[0]++;return 1;
}
U64 probe_call(U64 input,U64 base,U64 limit){
 U64 which=storage.selected;if(which>1)return 0;struct CallData *c=&storage.call[which];U64 n=c->call_count++;if(n>=8){c->controls[0]++;return 0;}
 c->call_events[n][0]=input-c->frame[1];c->call_events[n][1]=base;c->call_events[n][2]=limit;return 1;
}
U64 probe_local_load(U64 value){
 U64 which=storage.selected;if(which>1)return 0;struct CallData *c=&storage.call[which];U64 n=c->local_load_count++;if(n>=8){c->controls[0]++;return 0;}c->local_loads[n][0]=value;c->local_loads[n][1]=c->controls[2];return value;
}
char parser_license[] SEC("license")="GPL";
