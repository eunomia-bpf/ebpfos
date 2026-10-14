// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_read(U64 address,U64 role){
 U64 off=address-(role?REJECT_BASE:ADDRESS_BASE),value=0;
 if(!role && off<INPUT_BYTES)value=storage.input[off];
 else if(role==1 && off<REJECT_BYTES)value=storage.reject[off];
 else storage.control[0]++;
 U64 n=storage.control[1]++;
 if(n<TRACE_EVENTS)storage.trace[n]=(role<<32)|(off<<8)|value;else storage.control[0]++;
 return value;
}
char strcspn_license[] __attribute__((section("license")))="GPL";
