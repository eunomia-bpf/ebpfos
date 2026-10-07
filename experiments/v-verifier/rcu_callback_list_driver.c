/* SPDX-License-Identifier: GPL-2.0-only */
/* Owned callback records; all list algorithms are original Linux IR. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
#define INLINE __attribute__((always_inline)) inline
#define NOINLINE __attribute__((noinline))
struct request { unsigned int function, seed; unsigned long long state[40]; };
extern void rcu_cblist_init(struct rcu_cblist *);
extern void rcu_cblist_enqueue(struct rcu_cblist *, struct callback_head *);
extern void rcu_cblist_flush_enqueue(struct rcu_cblist *, struct rcu_cblist *,
                                     struct callback_head *);
extern struct callback_head *rcu_cblist_dequeue(struct rcu_cblist *);
_Static_assert(sizeof(struct rcu_cblist) == 24, "configured list layout");
_Static_assert(sizeof(struct callback_head) == 16, "configured callback layout");
struct storage {
  unsigned long long before;
  struct rcu_cblist source, destination, prepare, discard;
  struct callback_head nodes[4];
  unsigned long long after;
};

/* Normalize observed addresses only. No address is validated before use. */
static INLINE unsigned long long identity(const void *pointer, const struct storage *s)
{
  if (!pointer) return 0;
  if (pointer == &s->source.head) return 0x10;
  if (pointer == &s->destination.head) return 0x11;
  if (pointer == &s->prepare.head) return 0x12;
  if (pointer == &s->discard.head) return 0x13;
  if (pointer == &s->nodes[0]) return 0x100;
  if (pointer == &s->nodes[1]) return 0x101;
  if (pointer == &s->nodes[2]) return 0x102;
  if (pointer == &s->nodes[3]) return 0x103;
  return ~0ULL;
}
static INLINE void observe_list(struct request *request, unsigned int offset,
                               const struct rcu_cblist *list, const struct storage *s)
{
  const volatile struct rcu_cblist *observed = list;
  request->state[offset] = identity(observed->head, s);
  request->state[offset + 1] = identity(observed->tail, s);
  request->state[offset + 2] = observed->len;
}

static NOINLINE int callback_fixture(struct request *request)
{
  unsigned int seed = request->seed & 1023;
  unsigned int replacement = request->function & 1;
  unsigned long long guard = 0x123456789abcdef0ULL ^ seed;
  struct storage s = {0};
  s.before = s.after = guard;
  rcu_cblist_init(&s.source);
  rcu_cblist_init(&s.destination);
  rcu_cblist_init(&s.prepare);
  rcu_cblist_init(&s.discard);
  /* The source export produces every next field before a node is enqueued.
   * Callback functions are opaque NULL payloads; none is invoked. */
  rcu_cblist_flush_enqueue(&s.discard, &s.prepare, &s.nodes[0]);
  rcu_cblist_flush_enqueue(&s.discard, &s.prepare, &s.nodes[1]);
  rcu_cblist_flush_enqueue(&s.discard, &s.prepare, &s.nodes[2]);
  rcu_cblist_flush_enqueue(&s.discard, &s.prepare, &s.nodes[3]);
  rcu_cblist_init(&s.prepare);
  rcu_cblist_init(&s.discard);
  /* Vary source order and occupancy; destination contents are overwritten
   * by the original transfer operation and remain allocated in this call. */
  if (seed & 8) {
    if (seed & 2) rcu_cblist_enqueue(&s.source, &s.nodes[1]);
    if (seed & 1) rcu_cblist_enqueue(&s.source, &s.nodes[0]);
  } else {
    if (seed & 1) rcu_cblist_enqueue(&s.source, &s.nodes[0]);
    if (seed & 2) rcu_cblist_enqueue(&s.source, &s.nodes[1]);
  }
  if (seed & 4) rcu_cblist_enqueue(&s.destination, &s.nodes[2]);
  observe_list(request, 0, &s.source, &s);
  observe_list(request, 3, &s.destination, &s);
  rcu_cblist_flush_enqueue(&s.destination, &s.source,
                          replacement ? &s.nodes[3] : 0);
  observe_list(request, 6, &s.source, &s);
  observe_list(request, 9, &s.destination, &s);
  if (seed & 16) rcu_cblist_enqueue(&s.source, &s.nodes[2]);
  /* Empty, last-node and repeated-empty dequeue paths all execute.
   * Keep each returned pointer within the owning fixture's lifetime. */
  request->state[12] = identity(rcu_cblist_dequeue(&s.destination), &s);
  request->state[13] = identity(rcu_cblist_dequeue(&s.destination), &s);
  request->state[14] = identity(rcu_cblist_dequeue(&s.destination), &s);
  request->state[15] = identity(rcu_cblist_dequeue(&s.source), &s);
  request->state[16] = identity(rcu_cblist_dequeue(&s.source), &s);
  request->state[17] = identity(rcu_cblist_dequeue(&s.source), &s);
  observe_list(request, 18, &s.source, &s);
  observe_list(request, 21, &s.destination, &s);
  observe_list(request, 24, &s.prepare, &s);
  observe_list(request, 27, &s.discard, &s);
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 4; ++i) {
    volatile struct callback_head *observed = &s.nodes[i];
    request->state[30 + i * 2] = identity(observed->next, &s);
    request->state[31 + i * 2] = (unsigned long long)observed->func;
  }
  request->state[38] = s.before;
  request->state[39] = s.after;
  /* Keep a scalar result live across the fixture call. A void BPF callee
   * otherwise leaves its last pointer result in R0 at the return. */
  return request->seed & 1023;
}
SEC("syscall") int rcu_callback_list_driver(struct request *request)
{
  return callback_fixture(request);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void)
{
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 1024; ++seed) {
      struct request request = {.function = function, .seed = seed};
      printf("CASE %u %u %d\n", function, seed, rcu_callback_list_driver(&request));
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif
