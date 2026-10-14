// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_input(U64 tag){return input(&storage,tag);}
__attribute__((noinline)) void probe_edge(U64 phase){event(&storage,4,phase);}
char delay_tsc_license[] __attribute__((section("license")))="GPL";
