// SPDX-License-Identifier: GPL-2.0-only
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t positive_equal(void *);
extern uint64_t positive_other(void *, void *, bool);
extern uint64_t mixed_equal(void *);
extern uint64_t mixed_different(void *, void *);
extern uint64_t public_equal(void *);
extern uint64_t address_taken_equal(void *);
extern uint64_t tail_equal(void *, void *);
extern uint64_t noalias_equal(void *);
extern uint64_t recursive_equal(void *);
extern uint64_t typed_equal(void *, uint64_t *);
extern uint64_t byval_equal(uint64_t *);
extern uint64_t attributes_equal(uint64_t *);
int main(void) {
  char bytes[256];
  for (unsigned i = 0; i < 256; ++i) {
    void *a = bytes + i, *b = bytes + (255 - i);
    uint64_t diff = (uint64_t)(uintptr_t)b - (uint64_t)(uintptr_t)a;
    uint64_t value = (uint64_t)i << 48 | ((uint64_t)i * 98765431);
    uint64_t mutable = i;
    uint64_t r[] = {positive_equal(a), positive_other(a,b,i&1), mixed_equal(a),
      mixed_different(a,b), public_equal(a), address_taken_equal(a),
      tail_equal(a,b), noalias_equal(a), recursive_equal(a), typed_equal(a,&value),
      byval_equal(&value), attributes_equal(&mutable)};
    for (unsigned n = 0; n < 12; ++n) {
      if (r[n] != (n == 3 ? diff : (n == 9 || n == 10) ? value : n == 11 ? 43 : 0)) return 1;
      printf("%u %u %016llx\n", i,n,(unsigned long long)r[n]);
    }
  }
  return 0;
}
