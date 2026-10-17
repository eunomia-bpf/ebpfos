// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#define NOINLINE __attribute__((noinline))
#define TARGET(N) NOINLINE unsigned target_##N(unsigned x){return x^(0x01010101u*(N+1));}
TARGET(0) TARGET(1) TARGET(2) TARGET(3) TARGET(4) TARGET(5) TARGET(6) TARGET(7)
#define CASE(N) case N:return target_##N(x);
#define BASE CASE(0) CASE(1)
#define DISPATCH(N,CASES) NOINLINE unsigned dispatch_##N(unsigned x,unsigned selector){switch(selector){CASES default:return target_0(x);}}
DISPATCH(2,BASE)
DISPATCH(3,BASE CASE(2))
DISPATCH(4,BASE CASE(2) CASE(3))
DISPATCH(5,BASE CASE(2) CASE(3) CASE(4))
DISPATCH(6,BASE CASE(2) CASE(3) CASE(4) CASE(5))
DISPATCH(7,BASE CASE(2) CASE(3) CASE(4) CASE(5) CASE(6))
DISPATCH(8,BASE CASE(2) CASE(3) CASE(4) CASE(5) CASE(6) CASE(7))
struct State {unsigned selector,pad;unsigned long long result;};
