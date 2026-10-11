/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags) {
 __u64 tag=load_word(&s->version);r->version_seen=tag;
 if(op==RELEASE) {r->release_calls++;store_word(&h->release,arg);return arg;}
 if(op==CLAIM) {
  r->claims++;r->claim_previous=__sync_val_compare_and_swap(&s->version,ORIGINAL,BUSY);
  r->claim_won=r->claim_previous==ORIGINAL;return r->claim_previous;
 }
 if(op==COPY) {
  if(tag!=BUSY) {r->deferred++;return 16;}
  __u64 counter=load_word(&s->word0),marker=load_word(&s->word1);
  store_word(&s->word0,marker);store_word(&s->word1,counter);
  r->copies++;r->publish_previous=__sync_lock_test_and_set(&s->version,READY);return r->publish_previous;
 }
 if(op==READ) {
  r->reads++;
  if(tag!=ORIGINAL && tag!=READY) {r->deferred++;return 16;}
  r->read_value=tag==READY?load_word(&s->word1):load_word(&s->word0);
  r->read_return=r->read_value+arg;return r->read_return;
 }
 if(op==WRITE) {
  if(tag!=ORIGINAL && tag!=READY) {r->deferred++;return 16;}
  __u64 *counter=tag==READY?&s->word1:&s->word0;
  r->selected_version=tag;r->write_offset=tag==READY?8:0;
  if(flags & HOLD_ACCESS) pause_claim(h,1);
  if(flags & RESERVE_ACCESS) {
   r->access_previous=__sync_val_compare_and_swap(&s->version,tag,tag|ACTIVE);
   r->access_won=r->access_previous==tag;
   if(!r->access_won) {
    if(!(flags & (RETRY_KEEP_LAYOUT|RETRY_SELECT_LAYOUT))) {r->deferred++;return 11;}
    r->retry_attempts++;
    __u64 current=load_word(&s->version);
    if(current!=ORIGINAL && current!=READY) {r->deferred++;return 16;}
    r->retry_expected=current;
    r->retry_previous=__sync_val_compare_and_swap(&s->version,current,current|ACTIVE);
    r->retry_won=r->retry_previous==current;
    if(!r->retry_won) {r->deferred++;return 11;}
    tag=current;
    if(flags & RETRY_SELECT_LAYOUT) {
     counter=tag==READY?&s->word1:&s->word0;
     r->selected_version=tag;r->write_offset=tag==READY?8:0;
    }
   }
   r->reserved_version=tag;
  }
  r->write_before=__sync_fetch_and_add(counter,arg);
  r->write_return=r->write_before+arg;r->writes++;
  __sync_fetch_and_add(&s->sum,r->write_return);__sync_fetch_and_add(&s->calls,1);
  if(flags & RESERVE_ACCESS) {store_word(&s->version,tag);r->access_released++;}
  if(flags & HOLD_ACCESS) store_word(&h->done,1);
  return r->write_return;
 }
 return 0;
}
