// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 off,U64 flags,U64 value){U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;}
__attribute__((noinline)) U64 load32(U64 index,U64 volatility){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}if(volatility)return *(volatile U32 *)(storage.input+index);return storage.input[index];}
__attribute__((noinline)) U64 load64(U64 index,U64 volatility){if(index>=sizeof(storage.input)/8){storage.control[0]++;return 0;}if(volatility)return *(volatile U64 *)((U64 *)storage.input+index);return ((U64 *)storage.input)[index];}
__attribute__((noinline)) void store32(U64 index,U64 value){if(index>=INPUT_WORDS){storage.control[0]++;return;}*(volatile U32 *)(storage.input+index)=value;}
__attribute__((noinline)) void store64(U64 index,U64 value){if(index>=sizeof(storage.input)/8){storage.control[0]++;return;}*(volatile U64 *)((U64 *)storage.input+index)=value;}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer,U64 volatility){U64 off=address-ADDRESS_BASE,value=0;if(width==4 && !(off&3))value=load32(off/4,volatility);else if(width==8 && !(off&7))value=load64(off/8,volatility);else storage.control[0]++;event(off,volatility|(width<<1)|(pointer<<9),value);return value;}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value,U64 pointer,U64 volatility){U64 off=address-ADDRESS_BASE;if(width==8 && !(off&7))store64(off/8,value);else storage.control[0]++;event(off,volatility|(width<<1)|256|(pointer<<9),value);}
__attribute__((noinline)) void probe_edge(U64 phase){event(phase,0,0);}
__attribute__((noinline)) void actor_write(U64 off,U64 width,U64 value){if(width==8)store64(off/8,value);else store32(off/4,value);event(off,ACTOR_FLAG|(width<<1)|256,value);}
__attribute__((noinline)) void probe_before_check(void){U64 stage=storage.control[2]++;if(stage>=storage.control[3])return;for(unsigned slot=0;slot<2;slot++)actor_write(CLEAR_BASE+8+8*slot,8,sample_value(stage+1,slot,storage.control[6]));U32 next=storage.input[CLEAR_BASE/4]+storage.control[4];actor_write(CLEAR_BASE,4,next);}
char seek_data_license[] __attribute__((section("license")))="GPL";
