// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
// Defined by moving the already emitted operation into this typed helper.
extern U64 bound_compare(U64 *ptr,U64 expected,U64 desired);
__attribute__((noinline)) U64 load_word(U64 index){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}return *(volatile U64 *)(storage.input+index);}
__attribute__((noinline)) void store_word(U64 index,U64 value){if(index>=INPUT_WORDS){storage.control[0]++;return;}*(volatile U64 *)(storage.input+index)=value;}
__attribute__((noinline)) U64 probe_read(U64 address,U64 volatility){U64 off=address-ADDRESS_BASE,value=0;if(!(off&7))value=load_word(off/8);else storage.control[0]++;event(&storage,off,16|volatility,value);return value;}
__attribute__((noinline)) void probe_write(U64 address,U64 value){U64 off=address-ADDRESS_BASE;if(!(off&7))store_word(off/8,value);else storage.control[0]++;event(&storage,off,272,value);}
__attribute__((noinline)) U64 probe_cas(U64 address,U64 expected,U64 desired){U64 off=address-ADDRESS_BASE;if((off&7) || off/8>=INPUT_WORDS){storage.control[0]++;return 0;}U64 index=off/8,stage=storage.control[2]++,plan=storage.control[3],failures=plan&255,style=(plan>>8)&255,identity=storage.control[4];if(stage<failures){U64 old=staged_old(expected,stage,failures,style),last=external_last(identity,stage),sample=external_sample(identity,stage);store_word(index,old);event(&storage,off,ACTOR_FLAG|272,old);store_word(index-1,last);event(&storage,off-8,ACTOR_FLAG|272,last);store_word(index-2,sample);event(&storage,off-16,ACTOR_FLAG|272,sample);}
 event(&storage,off,EXPECT_FLAG|16,expected);event(&storage,off,DESIRED_FLAG|16,desired);U64 old=bound_compare(storage.input+index,expected,desired);event(&storage,off,OBSERVED_FLAG|16,old);if(old==expected)event(&storage,off,272,desired);return old;}
__attribute__((noinline)) void probe_edge(U64 phase){event(&storage,phase,0,0);}
char perf_period_license[] __attribute__((section("license")))="GPL";
