/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s, struct migration_progress *j, struct hold_control *h, struct observations *r, unsigned op, __u64 arg) {
 __u64 tag = load_word(&s->version);
 r->version_seen = tag;
 if (op == RELEASE) { store_word(&h->release, 1); return 1; }
 if (op == CLAIM) {
  __u64 previous = __sync_val_compare_and_swap(&s->version, ORIGINAL, BUSY);
  r->claim_previous = previous; r->claim_won = previous == ORIGINAL; r->claims++;
  if (r->claim_won) store_word(&j->claimed, 1);
  return previous;
 }
 if (op == PREFIX) {
  r->prefix_calls++;
  if (!load_word(&j->claimed) || tag != BUSY) return 0;
  __u64 phase = arg & RESERVE ? __sync_val_compare_and_swap(&j->phase, NOT_STARTED, COPYING) : load_word(&j->phase);
  r->phase_seen = phase;
  if (phase != NOT_STARTED) { r->prefix_skipped++; return 0; }
  store_word(&j->saved_counter, load_word(&s->word0));
  store_word(&s->word0, load_word(&s->word1));
  r->prefix_applied++;
  if (arg & HOLD) pause_prefix(h);
  store_word(&j->phase, PREFIX_DONE);
  if (arg & HOLD) store_word(&h->done, 1);
  return load_word(&j->saved_counter);
 }
 if (op == SUFFIX) {
  r->suffix_calls++;
  if (!load_word(&j->claimed) || tag != BUSY || load_word(&j->phase) != PREFIX_DONE) return 0;
  store_word(&s->word1, load_word(&j->saved_counter));
  store_word(&j->phase, FINISHED);
  r->suffix_applied++;
  r->publish_previous = __sync_lock_test_and_set(&s->version, READY);
  return r->publish_previous;
 }
 if (op == READ) {
  r->reads++;
  __u64 counter = tag == READY ? load_word(&s->word1) : load_word(&s->word0);
  r->read_value = counter; r->read_return = counter + arg;
  return r->read_return;
 }
 if (op == WRITE) {
  __u64 *counter = tag == READY ? &s->word1 : &s->word0;
  r->write_before = load_word(counter);
  __u64 value = r->write_before + arg;
  store_word(counter, value);
  __sync_fetch_and_add(&s->sum, value); __sync_fetch_and_add(&s->calls, 1);
  r->writes++; r->write_return = value;
  return value;
 }
 return 0;
}
