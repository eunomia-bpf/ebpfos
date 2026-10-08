/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdint.h>
uint64_t call_count;
__attribute__((noinline)) void call_effect(void) { ++call_count; }
__attribute__((noinline)) void call_reset(uint64_t seed) { call_count = seed; }
__attribute__((noinline)) uint64_t call_scalar64(uint32_t x,uint64_t y) { return x+y; }
__attribute__((noinline)) uint32_t call_scalar32(uint32_t x,uint64_t y) { return x^(uint32_t)y; }
__attribute__((noinline)) uint64_t *call_scalar_pointer(uint64_t *p,uint32_t x) { *p+=x;return p; }
