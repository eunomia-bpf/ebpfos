// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_global(U64 site){return replay_global(&storage,site);}
__attribute__((noinline)) U64 probe_port(U64 port,U64 site){return replay_port(&storage,port,site);}
char pm_license[] __attribute__((section("license")))="GPL";
