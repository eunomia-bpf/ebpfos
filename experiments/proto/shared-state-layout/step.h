/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step_effect(struct shared_state *s, struct observations *r, __u64 delta) {
 r->before = s->counter;
 s->counter += delta;
 r->after = s->counter;
 s->sum += s->counter;
 s->calls++;
 r->helper_calls++;
 r->generation = GENERATION;
 return r->after;
}
