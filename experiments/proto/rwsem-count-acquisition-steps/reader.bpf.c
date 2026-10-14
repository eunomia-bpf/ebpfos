// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 off,U64 flags,U64 value){U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;}
__attribute__((noinline)) U64 probe_read(U64 address){U64 off=address-ADDRESS_BASE,value=0;if(off<=sizeof(storage.input)-8 && !(off&7))value=storage.input[off/8];else storage.control[0]++;event(off,17,value);return value;}
__attribute__((noinline)) U64 atomic_word(U64 index,U64 expected,U64 desired){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}return __sync_val_compare_and_swap(storage.input+index,expected,desired);}
__attribute__((noinline)) void stage_word(U64 index,U64 value){if(index>=INPUT_WORDS){storage.control[0]++;return;}storage.input[index]=value;}
__attribute__((noinline)) U64 probe_cas(U64 address,U64 expected,U64 desired){U64 off=address-ADDRESS_BASE;if(off>sizeof(storage.input)-8 || (off&7)){storage.control[0]++;return 0;}U64 stage=storage.control[2]++,failures=storage.control[3]&255,style=(storage.control[3]>>8)&255;if(stage<failures){U64 value=staged(expected,stage,failures,style);stage_word(off/8,value);event(off,ACTOR_FLAG|272,value);}event(off,EXPECT_FLAG|16,expected);event(off,DESIRED_FLAG|16,desired);U64 old=atomic_word(off/8,expected,desired);event(off,OBSERVED_FLAG|16,old);if(old==expected)event(off,272,desired);return old;}
__attribute__((noinline)) void probe_edge(U64 phase){event(phase,0,0);}
char rwsem_count_license[] __attribute__((section("license")))="GPL";
