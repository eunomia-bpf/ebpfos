// SPDX-License-Identifier: GPL-2.0-only
#include "bit_count_fixture.h"
static volatile struct count_state { unsigned long bias; } count_state;
__attribute__((noinline)) unsigned int clz32_zero(unsigned int x)
{ return x?__builtin_clz(x):32; }
__attribute__((noinline)) unsigned int ctz32_zero(unsigned int x)
{ return x?__builtin_ctz(x):32; }
__attribute__((noinline)) unsigned int clz64_zero(unsigned long x)
{ return x?__builtin_clzl(x):64; }
__attribute__((noinline)) unsigned int ctz64_zero(unsigned long x)
{ return x?__builtin_ctzl(x):64; }
__attribute__((noinline)) unsigned int clz32_nonzero(unsigned int x)
{ return __builtin_clz(x); }
__attribute__((noinline)) unsigned int ctz32_nonzero(unsigned int x)
{ return __builtin_ctz(x); }
__attribute__((noinline)) unsigned int clz64_nonzero(unsigned long x)
{ return __builtin_clzl(x); }
__attribute__((noinline)) unsigned int ctz64_nonzero(unsigned long x)
{ return __builtin_ctzl(x); }
__attribute__((noinline)) unsigned int pop32(unsigned int x)
{ return __builtin_popcount(x); }
__attribute__((noinline)) unsigned int pop64(unsigned long x)
{ return __builtin_popcountl(x) + count_state.bias; }
