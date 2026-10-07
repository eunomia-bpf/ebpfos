// SPDX-License-Identifier: GPL-2.0-only
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t positive(int64_t, bool);
extern uint64_t positive_phi(int64_t, bool);
extern uint64_t positive_cfg(int64_t, bool);
extern uint64_t positive_many(int64_t, bool);
extern uint64_t positive_decode(int64_t);
extern uint64_t positive_decode_high(int64_t);
int main(void) {
  for (int64_t index = -63; index <= 63; ++index)
    for (unsigned nullbase = 0; nullbase <= 1; ++nullbase) {
      uint64_t a = positive(index, nullbase), b = positive_phi(index, nullbase);
      uint64_t c = positive_cfg(index, nullbase);
      uint64_t d = positive_many(index, nullbase);
      if (c != a || a != ((uint64_t)index & 3) || b != a) return 1;
      uint64_t expected = ((uint64_t)index & 1) +
          (((uint64_t)index & 3) << 1) + (((uint64_t)index & 7) << 4);
      if (d != expected) return 2;
      uint64_t e = positive_decode(index), f = positive_decode_high(index);
      if (e != (((uint64_t)index & 3) == 1 ? 77 : 99) ||
          f != (((uint64_t)index & 3) == 1 ? 0 : 99)) return 3;
      printf("%lld %u %llu %llu %llu %llu %llu %llu\n", (long long)index, nullbase,
             (unsigned long long)a, (unsigned long long)b, (unsigned long long)c,
             (unsigned long long)d, (unsigned long long)e, (unsigned long long)f);
    }
}
