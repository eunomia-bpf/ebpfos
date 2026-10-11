/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline void step_call(struct shared_state *s, struct observations *r, __u64 delta) {
 r->writer_before = s->counter;
 s->counter += delta;
 r->writer_return = s->counter;
 s->sum += s->counter;
 s->calls++;
 r->writer_calls++;
 r->reader_counter = s->counter;
 r->reader_return = s->counter + delta + 11;
 r->reader_calls++;
}
static __attribute__((always_inline)) inline void step_swap(struct shared_state *s) {
 __u64 counter = s->counter;
 s->counter = s->marker;
 s->marker = counter;
}
static __attribute__((always_inline)) inline void step_migrate(struct shared_state *s, struct undo_record *j, struct observations *r) {
 j->active = 1;
 j->identity = s->identity;
 j->key = 0;
 j->permit = 0;
 step_swap(s);
 r->migrations++;
}
static __attribute__((always_inline)) inline void step_check(struct shared_state *s, struct undo_record *j, struct observations *r) {
 if (!j->active) return;
 r->checked_identity = s->identity;
 j->permit = s->identity == j->identity;
 r->check_matches = j->permit;
 r->checks++;
}
static __attribute__((always_inline)) inline void step_apply(struct shared_state *s, struct undo_record *j, struct observations *r, unsigned recheck) {
 if (!j->active) return;
 r->saved_identity = j->identity;
 r->current_identity = s->identity;
 r->apply_identity = s->identity;
 if (!j->permit || (recheck && s->identity != j->identity)) r->undo_skipped++;
 else { step_swap(s); r->undo_applied++; }
 j->active = 0;
}
