// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 load_word(U64 index){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}return *(volatile U64 *)(storage.input+index);}
__attribute__((noinline)) void stage_word(U64 index,U64 value){if(index>=INPUT_WORDS){storage.control[0]++;return;}*(volatile U64 *)(storage.input+index)=value;}
__attribute__((noinline)) U64 atomic_word(U64 index,U64 expected,U64 desired){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}return __sync_val_compare_and_swap(storage.input+index,expected,desired);}
__attribute__((noinline)) U64 probe_read(U64 address){U64 off=address-ADDRESS_BASE,value=0;if(!(off&7))value=load_word(off/8);else storage.control[0]++;event(&storage,off,17,value);return value;}
__attribute__((noinline)) U64 probe_cas(U64 address,U64 expected,U64 desired){U64 off=address-ADDRESS_BASE;if((off&7) || off/8>=INPUT_WORDS){storage.control[0]++;return 0;}U64 stage=storage.control[2]++,plan=storage.control[3],failures=plan&255,style=(plan>>8)&255;if(stage<failures){U64 old=staged_old(expected,stage,style);stage_word(off/8,old);event(&storage,off,ACTOR_FLAG|272,old);}event(&storage,off,EXPECT_FLAG|16,expected);event(&storage,off,DESIRED_FLAG|16,desired);U64 old=atomic_word(off/8,expected,desired);event(&storage,off,OBSERVED_FLAG|16,old);if(old==expected)event(&storage,off,272,desired);return old;}
__attribute__((noinline)) void probe_edge(U64 phase){event(&storage,phase,0,0);}
char dumpable_scalar_license[] __attribute__((section("license")))="GPL";
