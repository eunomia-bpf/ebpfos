// SPDX-License-Identifier: GPL-2.0-only
#include <stdint.h>
static volatile uint64_t events[64];
static unsigned cursor;
__attribute__((noinline)) static void event(uint64_t index, uint64_t value) {
  events[cursor++] = (index << 32) | value;
}
uint64_t read_event(unsigned index) { return events[index]; }
void reset_events(void) { cursor = 0; }
unsigned event_count(void) { return cursor; }
__attribute__((noinline, minsize)) void finite_effects(volatile uint64_t *output, uint64_t base, unsigned enter) {
  if (!enter) return;
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < 5; ++i) {
    output[i] = base + i;
    event(i, output[i]);
  }
}
__attribute__((noinline, minsize)) void unknown(volatile uint64_t *output, unsigned count) {
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < count; ++i) output[i] = i;
}
__attribute__((noinline, minsize)) void early(volatile uint64_t *output) {
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < 5; ++i) {
    if (!output[i]) break;
    output[i] += 1;
  }
}
__attribute__((noinline, minsize)) void large(volatile uint64_t *output) {
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < 33; ++i) output[i] += 2;
}
__attribute__((noinline, minsize)) uint64_t atomic(_Atomic(uint64_t) *output) {
  uint64_t sum = 0;
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < 5; ++i)
    sum += __c11_atomic_fetch_add(output + i, 7, __ATOMIC_SEQ_CST);
  return sum;
}
