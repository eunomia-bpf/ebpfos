/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdint.h>
uint64_t call_count;
__attribute__((noinline)) void call_effect(void) { ++call_count; }
__attribute__((noinline)) void call_reset(uint64_t seed) { call_count = seed; }
