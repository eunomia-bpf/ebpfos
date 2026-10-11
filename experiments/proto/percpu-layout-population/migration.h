/* SPDX-License-Identifier: GPL-2.0-only */
/* Explicit fixture migration; each retained field keeps its value. */
static __attribute__((always_inline)) inline void step_migrate(struct shared_state *s, struct observations *r) {
 __u64 counter = s->counter, marker = s->marker;
 s->counter = marker; s->marker = counter;
 r->migrations++;
}
