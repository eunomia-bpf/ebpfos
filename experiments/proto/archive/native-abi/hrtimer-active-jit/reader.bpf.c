// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-ADDRESS_BASE,value=0;writer_before(&storage,offset,width);
 // These are the six source fields, with constant addresses in this private
 // fixture. The initial variable-address adapter lost its checked offset.
 if(offset==TIMER_OFFSET+TIMER_BASE_OFFSET && width==8)
  __builtin_memcpy(&value,storage.input+TIMER_OFFSET+TIMER_BASE_OFFSET,8);
 else if(offset==TIMER_OFFSET+TIMER_STATE_OFFSET && width==1)
  value=storage.input[TIMER_OFFSET+TIMER_STATE_OFFSET];
 else if(offset==BASE0_OFFSET+BASE_SEQ_OFFSET && width==4)
  __builtin_memcpy(&value,storage.input+BASE0_OFFSET+BASE_SEQ_OFFSET,4);
 else if(offset==BASE1_OFFSET+BASE_SEQ_OFFSET && width==4)
  __builtin_memcpy(&value,storage.input+BASE1_OFFSET+BASE_SEQ_OFFSET,4);
 else if(offset==BASE0_OFFSET+BASE_RUNNING_OFFSET && width==8)
  __builtin_memcpy(&value,storage.input+BASE0_OFFSET+BASE_RUNNING_OFFSET,8);
 else if(offset==BASE1_OFFSET+BASE_RUNNING_OFFSET && width==8)
  __builtin_memcpy(&value,storage.input+BASE1_OFFSET+BASE_RUNNING_OFFSET,8);
 else storage.control[12]++;
 U64 count=storage.control[13]++;
 if(count<TRACE_EVENTS){storage.trace[count][0]=offset;storage.trace[count][1]=(width<<1)|(pointer?512:0);storage.trace[count][2]=value;}
 else storage.control[12]++;
 return value;
}
char timer_jit_license[] __attribute__((section("license")))="GPL";
