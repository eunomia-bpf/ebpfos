/* SPDX-License-Identifier: GPL-2.0-only */
/* Original Linux exports construct and update a private segmented list. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
#define INLINE __attribute__((always_inline)) inline
#define NOINLINE __attribute__((noinline))
struct request { unsigned int function, seed; unsigned long long state[40]; };
extern void rcu_segcblist_init(struct rcu_segcblist *);
extern void rcu_segcblist_add_len(struct rcu_segcblist *, long);
_Static_assert(sizeof(struct rcu_segcblist) == 120, "configured list layout");
static struct {
  unsigned long long before;
  struct rcu_segcblist list;
  unsigned long long after;
} storage;

static INLINE unsigned long long identity(const void *pointer)
{
  if (!pointer) return 0;
  if (pointer == &storage.list.head) return 1;
  return ~0ULL;
}
static NOINLINE int counter_fixture(struct request *request)
{
  unsigned int seed = request->seed & 1023;
  unsigned int reverse = request->function & 1;
  long initial = seed & 255;
  long delta = (seed >> 5) + 1;
  long first = reverse ? -delta : delta;
  storage.before = storage.after = 0xfedcba9876543210ULL ^ seed;
  rcu_segcblist_init(&storage.list);
  rcu_segcblist_add_len(&storage.list, initial);
  volatile struct rcu_segcblist *observed = &storage.list;
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  request->state[0] = observed->len;
  request->state[1] = first;
  rcu_segcblist_add_len(&storage.list, first);
  request->state[2] = observed->len;
  request->state[3] = -first;
  rcu_segcblist_add_len(&storage.list, -first);
  request->state[4] = observed->len;
  request->state[5] = identity(observed->head);
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 4; ++i) {
    request->state[6 + i] = identity(observed->tails[i]);
    request->state[10 + i] = observed->seglen[i];
    request->state[15 + i] = observed->gp_seq[i];
  }
  request->state[14] = observed->flags;
  request->state[19] = *(volatile unsigned long long *)&storage.before;
  request->state[20] = *(volatile unsigned long long *)&storage.after;
  rcu_segcblist_init(&storage.list);
  request->state[21] = observed->len;
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 4; ++i) {
    request->state[22 + i] = identity(observed->tails[i]);
    request->state[27 + i] = observed->gp_seq[i];
    request->state[31 + i] = observed->seglen[i];
  }
  request->state[26] = observed->flags;
  request->state[35] = identity(observed->head);
  /* Include constructor-untouched trailing padding in the byte comparison. */
  volatile unsigned char *bytes = (volatile unsigned char *)observed;
#pragma clang loop unroll(full)
  for (unsigned int i = 113; i < 120; ++i)
    request->state[36] |= (unsigned long long)bytes[i] << ((i - 113) * 8);
  request->state[37] = *(volatile unsigned long long *)&storage.before;
  request->state[38] = *(volatile unsigned long long *)&storage.after;
  request->state[39] = observed->len;
  return seed;
}
SEC("syscall") int rcu_ordered_count_driver(struct request *request)
{
  return counter_fixture(request);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void)
{
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 1024; ++seed) {
      struct request request = {.function = function, .seed = seed};
      printf("CASE %u %u %d\n", function, seed, rcu_ordered_count_driver(&request));
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif
