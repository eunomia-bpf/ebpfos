/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct journal_state *j,struct hold_control *h,struct observations *r,unsigned op,__u64 arg) {
 __u64 tag=load_word(&s->version);
 r->version_seen=tag;
 if (op==RELEASE) { r->release_calls++; store_word(&h->release,arg); return arg; }
 if (op==CLAIM) {
  r->claims++;
  r->claim_previous=__sync_val_compare_and_swap(&s->version,ORIGINAL,BUSY);
  r->claim_won=r->claim_previous==ORIGINAL;
  return r->claim_previous;
 }
 if (op==PREFIX) {
  r->prefix_calls++;
  __u64 start=load_word(&j->ownership),attempt=start & ~PHASE_MASK;
  if (tag!=BUSY || (start & PHASE_MASK)!=NOT_STARTED || __sync_val_compare_and_swap(&j->ownership,start,attempt|PREPARING)!=start) return 0;
  store_word(&j->saved_counter,load_word(&s->word0));
  store_word(&j->saved_valid,1);
  store_word(&j->ownership,attempt|COPYING);
  r->store_claim_previous=__sync_val_compare_and_swap(&j->ownership,attempt|COPYING,attempt|WRITING);
  if (r->store_claim_previous!=(attempt|COPYING)) return 0;
  store_word(&s->word0,load_word(&s->word1));
  r->prefix_stores++;r->prefix_failures++;
  store_word(&j->ownership,attempt|STORES_DONE);
  return 5; /* Injected returning EIO after the overwrite. */
 }
 if (op==ABORT) {
  r->abort_calls++;
  r->undo_valid_seen=0;r->undo_value=0;r->owned_word=0;r->compared_word=0;r->undo_claim_won=0;r->abort_word_previous=0;
  if (tag!=BUSY) return 0;
  /* Both orders retain exactly the word they sampled for the final CAS.
   * The pause separates ownership from data, allowing reuse between reads. */
  if (arg & OWNERSHIP_FIRST) r->owned_word=load_word(&j->ownership);
  else {
   r->undo_valid_seen=load_word(&j->saved_valid);
   r->undo_value=load_word(&j->saved_counter);
  }
  if (arg & HOLD_BETWEEN_SAMPLES) pause_claim(h,1);
  if (arg & OWNERSHIP_FIRST) {
   r->undo_valid_seen=load_word(&j->saved_valid);
   r->undo_value=load_word(&j->saved_counter);
  } else r->owned_word=load_word(&j->ownership);
  r->compared_word=r->owned_word;
  if ((r->compared_word & PHASE_MASK)==STORES_DONE) {
   r->abort_word_previous=__sync_val_compare_and_swap(&j->ownership,r->compared_word,(r->compared_word & ~PHASE_MASK)|ABORTING);
   r->undo_claim_won=r->abort_word_previous==r->compared_word;
  }
  if (!r->undo_claim_won) {
   r->abort_rejected++;
   if (arg & HOLD_BETWEEN_SAMPLES) store_word(&h->done,1);
   return 125; /* Sampled attempt no longer owns this recovery. */
  }
  if (r->undo_valid_seen) { store_word(&s->word0,r->undo_value); r->undo_applied++; }
  store_word(&j->saved_valid,0);
  store_word(&j->ownership,(r->compared_word & ~PHASE_MASK)+ATTEMPT_UNIT);
  __u64 previous=__sync_lock_test_and_set(&s->version,ORIGINAL);
  if (arg & HOLD_BETWEEN_SAMPLES) store_word(&h->done,1);
  return previous;
 }
 if (op==READ) {
  r->reads++;
  if (tag==BUSY) { r->deferred++; r->read_value=0; r->read_return=0; return 0; }
  r->read_value=load_word(&s->word0); r->read_return=r->read_value+arg;
  return r->read_return;
 }
 if (op==WRITE) {
  if (tag==BUSY) { r->deferred++; return 0; }
  r->write_before=load_word(&s->word0);
  __u64 value=r->write_before+arg; store_word(&s->word0,value);
  __sync_fetch_and_add(&s->sum,value); __sync_fetch_and_add(&s->calls,1);
  r->writes++; r->write_return=value; return value;
 }
 return 0;
}
