// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) void probe_event(U64 off,U64 flags,U64 value){U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;}
__attribute__((noinline)) U64 load64(U64 index){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}return *(volatile U64 *)(storage.input+index);}
__attribute__((noinline)) void store64(U64 index,U64 value){if(index>=INPUT_WORDS){storage.control[0]++;return;}*(volatile U64 *)(storage.input+index)=value;}
__attribute__((noinline)) U64 probe_read(U64 address){U64 off=address-ADDRESS_BASE,value=0;if(!(off&7))value=load64(off/8);else storage.control[0]++;probe_event(off,17,value);return value;}
__attribute__((noinline)) void probe_before_poll(){U64 stage=storage.control[2]++,plan=storage.control[3],value=poll_word(storage.frame[0],plan&255,(plan>>8)&255,(U32)(plan>>16),stage);store64(HPET_OFFSET/8,value);probe_event(HPET_OFFSET,ACTOR_FLAG|272,value);}
__attribute__((noinline)) void probe_after_poll(U64 sample){U64 value=after_word(storage.frame[0],(U32)(storage.control[3]>>16),sample);store64(HPET_OFFSET/8,value);probe_event(HPET_OFFSET,ACTOR_FLAG|272,value);}
__attribute__((noinline)) void probe_edge(U64 phase){probe_event(phase,0,0);}
char hpet_wait_license[] __attribute__((section("license")))="GPL";
