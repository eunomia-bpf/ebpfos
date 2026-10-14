// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_read(U64 address){U64 off=address-ADDRESS_BASE,value=0;if(off<INPUT_BYTES)value=storage.input[off];else storage.control[0]++;event(&storage,off,1,value);return value;}
__attribute__((noinline)) void probe_edge(U64 phase){event(&storage,EDGE_TAG,0,phase);}
char bug_prefix_license[] __attribute__((section("license")))="GPL";
