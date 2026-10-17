/* SPDX-License-Identifier: GPL-2.0-only */
/* One entry-slot ABI family; diagnostic symbols, never original-function credit. */
#ifndef SLOT_DELTA
#define SLOT_DELTA 0
#endif
#ifdef SC_SLOT_BPF
#define SLOT_ATTR __attribute__((__noinline__, __used__))
#define SLOT_CONSTANT_BARRIER asm volatile("" ::: "memory")
#else
#define SLOT_ATTR __attribute__((__noinline__, __used__, __no_instrument_function__))
#define SLOT_CONSTANT_BARRIER asm volatile("" ::: "memory")
#endif
SLOT_ATTR unsigned long long sc_slot_fixture_0(void) { SLOT_CONSTANT_BARRIER;return 17 + SLOT_DELTA; }
SLOT_ATTR unsigned long long sc_slot_fixture_1(unsigned long long a) { return (a ^ 33) + SLOT_DELTA; }
SLOT_ATTR unsigned long long sc_slot_fixture_2(unsigned long long a, unsigned long long b) { return (a + b * 3) + SLOT_DELTA; }
SLOT_ATTR unsigned long long sc_slot_fixture_3(unsigned long long a, unsigned long long b, unsigned long long c) { return ((a ^ b) + c * 7) + SLOT_DELTA; }
SLOT_ATTR unsigned long long sc_slot_fixture_4(unsigned long long a, unsigned long long b, unsigned long long c, unsigned long long d) { return ((a * 9 + b) ^ (c + d * 11)) + SLOT_DELTA; }
SLOT_ATTR unsigned long long sc_slot_fixture_5(unsigned long long a, unsigned long long b, unsigned long long c, unsigned long long d, unsigned long long e) { return ((a + b) ^ (c * 13 + d)) + e + SLOT_DELTA; }
SLOT_ATTR long long sc_slot_fixture_6(int a, int b) { return (long long)a * 23 - b + SLOT_DELTA; }
SLOT_ATTR _Bool sc_slot_fixture_7(unsigned long long a, unsigned long long b) { return (a < b) ^ (SLOT_DELTA != 0); }
#ifdef SC_SLOT_BPF
SLOT_ATTR unsigned long long sc_slot_ftrace(unsigned long long a) { return a * 29 + SLOT_DELTA; }
#else
__attribute__((__noinline__, __used__)) unsigned long long sc_slot_ftrace(unsigned long long a) { return a * 29; }
#endif
