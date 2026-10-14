// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 off,U64 flags,U64 value){U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;}
__attribute__((noinline)) U64 load32(U64 index,U64 volatility){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}if(volatility)return *(volatile U32 *)(storage.input+index);return storage.input[index];}
__attribute__((noinline)) U64 load64(U64 index,U64 volatility){if(index>=sizeof(storage.input)/8){storage.control[0]++;return 0;}if(volatility)return *(volatile U64 *)((U64 *)storage.input+index);return ((U64 *)storage.input)[index];}
__attribute__((noinline)) void store32(U64 index,U64 value,U64 volatility){if(index>=INPUT_WORDS){storage.control[0]++;return;}if(volatility)*(volatile U32 *)(storage.input+index)=value;else storage.input[index]=value;}
__attribute__((noinline)) void store64(U64 index,U64 value,U64 volatility){if(index>=sizeof(storage.input)/8){storage.control[0]++;return;}if(volatility)*(volatile U64 *)((U64 *)storage.input+index)=value;else ((U64 *)storage.input)[index]=value;}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer,U64 volatility){U64 off=address-ADDRESS_BASE,value=0;if(width==4 && !(off&3))value=load32(off/4,volatility);else if(width==8 && !(off&7))value=load64(off/8,volatility);else storage.control[0]++;event(off,volatility|(width<<1)|(pointer<<9),value);return value;}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value,U64 pointer,U64 volatility){U64 off=address-ADDRESS_BASE;if(width==8 && !(off&7))store64(off/8,value,volatility);else if(width==4 && !(off&3))store32(off/4,value,volatility);else storage.control[0]++;event(off,volatility|(width<<1)|256|(pointer<<9),value);}
__attribute__((noinline)) void probe_edge(U64 phase){event(phase,0,0);}
__attribute__((noinline)) U64 atomic_word(U64 index,U64 expected,U64 desired){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}return __sync_val_compare_and_swap(storage.input+index,(U32)expected,(U32)desired);}
__attribute__((noinline)) void stage_word(U64 index,U64 value){if(index>=INPUT_WORDS){storage.control[0]++;return;}storage.input[index]=(U32)value;}
__attribute__((noinline)) U64 probe_cas(U64 address,U64 expected,U64 desired){
 U64 off=address-ADDRESS_BASE;if(off>sizeof(storage.input)-4 || (off&3)){storage.control[0]++;return 0;}
 U64 stage=storage.control[2]++,failures=storage.control[3]&255,style=(storage.control[3]>>8)&255;
 if(stage<failures){U64 value=style==2?expected^0x80000100ULL:((stage+1)*37+11);if(style==1 && stage+1==failures)value=0;if(value==expected)value^=512;stage_word(off/4,value);event(off,ACTOR_FLAG|8|256,value);}
 event(off,EXPECT_FLAG|8,expected);event(off,DESIRED_FLAG|8,desired);
 U64 old=atomic_word(off/4,expected,desired);event(off,OBSERVED_FLAG|8,old);if(old==expected)event(off,8|256,desired);return old;
}
char klist_init_license[] __attribute__((section("license")))="GPL";
