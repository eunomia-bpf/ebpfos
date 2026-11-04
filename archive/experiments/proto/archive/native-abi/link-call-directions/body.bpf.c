// SPDX-License-Identifier: GPL-2.0-only
#include "abi.h"
extern unsigned link_native_a(U64,U64) __attribute__((section(".ksyms")));
extern unsigned link_native_b(U64,U64) __attribute__((section(".ksyms")));
__attribute__((noinline)) unsigned compiled_leaf(U64 a,U64 b)
{return ((a+b)&65535U)|(GENERATION<<16);}
__attribute__((noinline)) unsigned compiled_import(U64 a,U64 b)
{
#if GENERATION==1
 return link_native_a(a,b)^64;
#else
 return link_native_b(a,b)^64;
#endif
}
__attribute__((section("raw_tp/link_fixture"),used)) unsigned root(U64 *ctx)
{return ctx[2]?compiled_import(ctx[0],ctx[1]):compiled_leaf(ctx[0],ctx[1]);}
char directions_license[] __attribute__((section("license"),used))="GPL";
