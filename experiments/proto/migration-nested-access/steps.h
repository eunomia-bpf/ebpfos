/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 nested_update(struct shared_state *s,struct observations *r,__u64 delta,__u64 *counter) {
 r->nested_before=__sync_fetch_and_add(counter,delta);r->nested_return=r->nested_before+delta;r->writes++;
 __sync_fetch_and_add(&s->sum,r->nested_return);__sync_fetch_and_add(&s->calls,1);return r->nested_return;
}
static __attribute__((noinline)) __u64 nested_acquire(struct shared_state *s,struct observations *r,__u64 delta) {
 __u64 word=load_word(&s->version),tag=word & 3;r->nested_calls++;r->nested_seen=word;
 if(tag!=ORIGINAL && tag!=READY) {r->nested_rejected++;r->deferred++;r->nested_return=16;return 16;}
 if(__sync_val_compare_and_swap(&s->version,word,word+ACTIVE)!=word) {r->nested_rejected++;r->deferred++;r->nested_return=11;return 11;}
 r->nested_reserved++;__u64 *counter=tag==READY?&s->word1:&s->word0;
 __u64 returned=nested_update(s,r,delta,counter);
 r->nested_release_previous=__sync_fetch_and_sub(&s->version,ACTIVE);r->nested_released++;return returned;
}
static __attribute__((noinline)) __u64 nested_borrow(struct shared_state *s,struct observations *r,__u64 delta,__u64 *counter) {
 r->nested_calls++;r->nested_seen=load_word(&s->version);r->nested_borrowed++;
 return nested_update(s,r,delta,counter);
}
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags) {
 __u64 word=load_word(&s->version),tag=word & 3;r->version_seen=word;
 if(op==RELEASE) {r->release_calls++;store_word(&h->release,arg);return arg;}
 if(op==CLOSE) {
  if(tag!=ORIGINAL) {r->deferred++;return 16;}
  r->claims++;r->claim_previous=__sync_fetch_and_or(&s->version,BUSY);
  r->claim_won=(r->claim_previous & 3)==ORIGINAL;return r->claim_previous;
 }
 if(op==COPY) {
  if(word!=BUSY) {r->deferred++;return 16;}
  __u64 counter=load_word(&s->word0),marker=load_word(&s->word1);
  store_word(&s->word0,marker);store_word(&s->word1,counter);
  r->copies++;r->publish_previous=__sync_lock_test_and_set(&s->version,READY);return r->publish_previous;
 }
 if(op==READ) {
  r->reads++;if(word!=ORIGINAL && word!=READY) {r->deferred++;return 16;}
  r->read_value=tag==READY?load_word(&s->word1):load_word(&s->word0);
  r->read_return=r->read_value+arg;return r->read_return;
 }
 if(op==WRITE || op==OUTER) {
  if(tag!=ORIGINAL && tag!=READY) {r->deferred++;return 16;}
  r->access_previous=__sync_val_compare_and_swap(&s->version,word,word+ACTIVE);
  r->access_won=r->access_previous==word;if(!r->access_won) {r->deferred++;return 11;}
  r->selected_version=tag;__u64 *counter=tag==READY?&s->word1:&s->word0;r->write_offset=tag==READY?8:0;
  r->write_before=__sync_fetch_and_add(counter,arg);r->write_return=r->write_before+arg;r->writes++;
  __sync_fetch_and_add(&s->sum,r->write_return);__sync_fetch_and_add(&s->calls,1);
  __u64 returned=r->write_return;
  if(op==OUTER) {
   r->outer_first_before=r->write_before;r->outer_first_return=r->write_return;
   if(flags & HOLD_ACCESS) pause_claim(h,1);
   if(flags & BORROW_OUTER_ACCESS) returned=nested_borrow(s,r,arg+2,counter);
   else returned=nested_acquire(s,r,arg+2);
  }
  r->access_release_previous=__sync_fetch_and_sub(&s->version,ACTIVE);r->access_released++;
  if(op==OUTER && (flags & HOLD_ACCESS)) store_word(&h->done,1);
  return returned;
 }
 return 0;
}
