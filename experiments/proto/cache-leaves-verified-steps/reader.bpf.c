// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_query(U64 leaf,U64 index){return query(&storage,leaf,index);}
__attribute__((noinline)) void probe_edge(U64 phase){event(&storage,EDGE_TAG,phase,0);}
char cache_leaves_license[] __attribute__((section("license")))="GPL";
