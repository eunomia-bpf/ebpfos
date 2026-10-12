// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_global(U64 tag,U64 width,U64 is_volatile) {
 U64 value=0;if(tag==64 && width==4)value=(unsigned)storage.globals[0];else if(tag==72 && width==8)value=storage.globals[1];else storage.control[9]++;
 event(&storage,tag,width|(is_volatile?512:0),value);return value;
}
__attribute__((noinline)) U64 probe_read(U64 offset,U64 width){return read_area(&storage,offset,width);}
__attribute__((noinline)) U64 probe_tsc(void){U64 value=storage.globals[2];event(&storage,128,1032,value);return value;}
char clock_license[] __attribute__((section("license")))="GPL";
