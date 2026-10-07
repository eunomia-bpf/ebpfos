// SPDX-License-Identifier: GPL-2.0-only
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t positive(int64_t, bool);
extern uint64_t positive_phi(int64_t, bool);
extern uint64_t positive_cfg(int64_t, bool);
int main(void) {
  for (int64_t index = -63; index <= 63; ++index)
    for (unsigned nullbase = 0; nullbase <= 1; ++nullbase) {
      uint64_t a = positive(index, nullbase), b = positive_phi(index, nullbase);
      uint64_t c = positive_cfg(index, nullbase);
      if (c != a || a != ((uint64_t)index & 3) || b != a) return 1;
      printf("%lld %u %llu %llu %llu\n", (long long)index, nullbase,
             (unsigned long long)a, (unsigned long long)b, (unsigned long long)c);
    }
}
