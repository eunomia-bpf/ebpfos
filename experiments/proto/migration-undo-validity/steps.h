/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s, struct journal_state *j, struct observations *r, unsigned op, __u64 arg) {
 __u64 tag = __sync_fetch_and_add(&s->version, 0);
 r->version_seen = tag;
 if (op == CLAIM) {
  r->claims++;
  r->claim_previous = __sync_val_compare_and_swap(&s->version, ORIGINAL, BUSY);
  r->claim_won = r->claim_previous == ORIGINAL;
  return r->claim_previous;
 }
 if (op == PREFIX) {
  r->prefix_calls++;
  if (tag != BUSY) return 0;
  r->phase_previous = __sync_val_compare_and_swap(&j->phase, NOT_STARTED, COPYING);
  if (r->phase_previous != NOT_STARTED) return 0;
  r->failpoint = arg;
  if (arg == BEFORE_SAVE) goto fail;
  j->saved_counter = s->word0;
  j->saved_valid = 1;
  if (arg == AFTER_SAVE) goto fail;
  s->word0 = s->word1;
 fail:
  r->prefix_failures++;
  return 5; /* Injected EIO: an ordinary returning source error. */
 }
 if (op == ABORT) {
  r->abort_calls++;
  if (tag != BUSY || j->phase != COPYING) return 0;
  r->undo_valid_seen = j->saved_valid;
  r->undo_value = j->saved_counter;
  if (arg && !j->saved_valid) r->undo_skipped++;
  else { s->word0 = j->saved_counter; r->undo_applied++; }
  j->saved_valid = 0;
  j->phase = NOT_STARTED;
  return __sync_lock_test_and_set(&s->version, ORIGINAL);
 }
 if (op == READ) {
  r->reads++;
  if (tag == BUSY) { r->deferred++; r->read_value=0; r->read_return=0; return 0; }
  r->read_value = s->word0;
  r->read_return = s->word0 + arg;
  return r->read_return;
 }
 if (op == WRITE) {
  if (tag == BUSY) { r->deferred++; return 0; }
  r->write_before = s->word0;
  s->word0 += arg;
  s->sum += s->word0;
  s->calls++;
  r->writes++;
  r->write_return = s->word0;
  return r->write_return;
 }
 return 0;
}
