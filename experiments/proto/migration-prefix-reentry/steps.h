/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s, struct migration_progress *j, struct observations *r, unsigned op, __u64 arg) {
 __u64 tag = __sync_fetch_and_add(&s->version, 0);
 r->version_seen = tag;
 if (op == CLAIM) {
  __u64 previous = __sync_val_compare_and_swap(&s->version, ORIGINAL, arg);
  r->claim_previous = previous;
  r->claim_won = previous == ORIGINAL;
  r->claims++;
  return previous;
 }
 if (op == PREFIX) {
  r->prefix_calls++;
  if (!r->claim_won || tag != BUSY) return 0;
  if (arg && j->phase != 0) { r->prefix_skipped++; return 0; }
  j->saved_counter = s->word0;
  s->word0 = s->word1;
  j->phase = 1;
  r->prefix_applied++;
  return j->saved_counter;
 }
 if (op == SUFFIX) {
  r->suffix_calls++;
  if (!r->claim_won || tag != BUSY || j->phase != 1) return 0;
  s->word1 = j->saved_counter;
  j->phase = 2;
  r->suffix_applied++;
  r->publish_previous = __sync_lock_test_and_set(&s->version, READY);
  return r->publish_previous;
 }
 if (op == READ) {
  r->reads++;
  if (tag == BUSY) { r->deferred++; r->read_value = 0; r->read_return = 0; return 0; }
  __u64 counter = tag == READY ? s->word1 : s->word0;
  r->read_value = counter;
  r->read_return = counter + arg;
  return r->read_return;
 }
 if (op == WRITE) {
  if (tag == BUSY) { r->deferred++; return 0; }
  __u64 *counter = tag == READY ? &s->word1 : &s->word0;
  r->write_before = *counter;
  *counter += arg;
  s->sum += *counter;
  s->calls++;
  r->writes++;
  r->write_return = *counter;
  return r->write_return;
 }
 return 0;
}
