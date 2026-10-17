// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
struct RecordMap {int (*type)[2];int (*max_entries)[1];unsigned *key;struct Record *value;};
struct RecordMap record_a __attribute__((section(".maps"),used));
struct RecordMap record_b __attribute__((section(".maps"),used));
static long (*read_kernel)(void *,unsigned,const void *)=(void *)113;
__attribute__((noinline)) U64 probe_read(U64 address,U64 role) {
 unsigned char value=0;if(read_kernel(&value,1,(void *)address))storage.control[0]++;U64 base=role?storage.frame[2]:storage.frame[1];U64 index=address-base,n=storage.control[1]++;
 if(role>1 || index>=INPUT_BYTES)storage.control[0]++;
 if(n<TRACE_EVENTS)storage.trace[n]=(role<<32)|(index<<8)|value;else storage.control[0]++;
 storage.control[2]++;return value;
}
char strpbrk_license[] __attribute__((section("license")))="GPL";
