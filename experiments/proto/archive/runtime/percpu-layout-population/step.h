/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step_write(struct shared_state *s, struct observations *r, __u64 delta) {
 r->writer_before = s->counter;
 s->counter += delta;
 r->writer_after = s->counter;
 s->sum += s->counter;
 s->calls++;
 r->writer_calls++;
 r->writer_generation = GENERATION;
 return r->writer_after;
}
static __attribute__((always_inline)) inline __u64 step_read(const struct shared_state *s, struct observations *r, __u64 bias) {
 r->reader_counter = s->counter;
 r->reader_calls++;
 r->reader_generation = GENERATION;
 return s->counter + bias;
}
