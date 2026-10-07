// SPDX-License-Identifier: GPL-2.0-only
#include <stdint.h>
#include <stdio.h>
extern uint64_t good(uint64_t, unsigned);
extern uint64_t volatile_control(void), escape_control(void), missing_control(void);
extern uint64_t initialized_control(void), conflict_first(void), conflict_second(void);
extern uint64_t alias_control(uint64_t *), nonaffine_control(unsigned);
extern uint64_t unbounded_control(unsigned), partial_control(unsigned);
extern uint64_t self_control(void);
extern uint64_t signed_control(_Bool);
int main(void) {
  for (unsigned i = 0; i < 256; ++i) {
    uint64_t value = ((uint64_t)i << 48) + i * 1234567ul;
    uint64_t dummy = 0;
    uint64_t r[] = {good(value,i),volatile_control(),escape_control(),missing_control(),
      initialized_control(),conflict_first(),conflict_second(),alias_control(&dummy),
      nonaffine_control(i),unbounded_control(i & 3),partial_control(i),self_control(),signed_control(0)};
    if (r[0] != value + (i & 3) || r[6] != 999 || r[11] || dummy != 31) return 1;
    for (unsigned j = 0; j < 13; ++j)
      printf("%u %u %016llx\n",i,j,(unsigned long long)r[j]);
  }
  return 0;
}
