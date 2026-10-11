/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((noinline)) __u64 nested_update(struct shared_state *target,struct observations *r,__u64 delta,__u64 *counter) {
 r->nested_calls++;r->nested_before=__sync_fetch_and_add(counter,delta);
 r->nested_return=r->nested_before+delta;r->writes++;
 __sync_fetch_and_add(&target->sum,r->nested_return);__sync_fetch_and_add(&target->calls,1);return r->nested_return;
}
static __attribute__((always_inline)) inline __u64 step(struct shared_state *outer,struct shared_state *target,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags) {
 if(op==OUTER) {
  __u64 word=load_word(&outer->version),tag=word & 3;r->version_seen=word;
  if(tag!=ORIGINAL && tag!=READY) {r->deferred++;return 16;}
  r->access_previous=__sync_val_compare_and_swap(&outer->version,word,word+ACTIVE);
  r->access_won=r->access_previous==word;if(!r->access_won) {r->deferred++;return 11;}
  r->selected_version=tag;__u64 *counter=tag==READY?&outer->word1:&outer->word0;r->write_offset=tag==READY?8:0;
  __u64 target_word=load_word(&target->version),target_tag=target_word & 3;
  if(target_tag!=ORIGINAL && target_tag!=READY) {
   r->deferred++;r->access_release_previous=__sync_fetch_and_sub(&outer->version,ACTIVE);r->access_released++;return 16;
  }
  if(flags & RESERVE_TARGET) {
   r->target_previous=__sync_val_compare_and_swap(&target->version,target_word,target_word+ACTIVE);
   if(r->target_previous!=target_word) {
    r->deferred++;r->access_release_previous=__sync_fetch_and_sub(&outer->version,ACTIVE);r->access_released++;return 11;
   }
   r->target_reserved++;
  }
  r->target_selected_version=target_tag;__u64 *target_counter=target_tag==READY?&target->word1:&target->word0;
  r->target_offset=target_tag==READY?8:0;
  r->outer_first_before=__sync_fetch_and_add(counter,arg);r->outer_first_return=r->outer_first_before+arg;
  r->write_before=r->outer_first_before;r->write_return=r->outer_first_return;r->writes++;
  __sync_fetch_and_add(&outer->sum,r->outer_first_return);__sync_fetch_and_add(&outer->calls,1);
  if(flags & HOLD_ACCESS) pause_claim(h,1);
  __u64 returned=nested_update(target,r,arg+2,target_counter);
  if(flags & RESERVE_TARGET) {r->target_release_previous=__sync_fetch_and_sub(&target->version,ACTIVE);r->target_released++;}
  r->access_release_previous=__sync_fetch_and_sub(&outer->version,ACTIVE);r->access_released++;
  if(flags & HOLD_ACCESS) store_word(&h->done,1);return returned;
 }
 __u64 word=load_word(&target->version),tag=word & 3;r->version_seen=word;
 if(op==RELEASE) {r->release_calls++;store_word(&h->release,arg);return arg;}
 if(op==CLOSE) {
  if(tag!=ORIGINAL) {r->deferred++;return 16;}
  r->claims++;r->claim_previous=__sync_fetch_and_or(&target->version,BUSY);
  r->claim_won=(r->claim_previous & 3)==ORIGINAL;return r->claim_previous;
 }
 if(op==COPY) {
  if(word!=BUSY) {r->deferred++;return 16;}
  __u64 counter=load_word(&target->word0),marker=load_word(&target->word1);
  store_word(&target->word0,marker);store_word(&target->word1,counter);
  r->copies++;r->publish_previous=__sync_lock_test_and_set(&target->version,READY);return r->publish_previous;
 }
 if(op==READ) {
  r->reads++;if(word!=ORIGINAL && word!=READY) {r->deferred++;return 16;}
  r->read_value=tag==READY?load_word(&target->word1):load_word(&target->word0);
  r->read_return=r->read_value+arg;return r->read_return;
 }
 if(op==WRITE) {
  if(tag!=ORIGINAL && tag!=READY) {r->deferred++;return 16;}
  r->access_previous=__sync_val_compare_and_swap(&target->version,word,word+ACTIVE);
  r->access_won=r->access_previous==word;if(!r->access_won) {r->deferred++;return 11;}
  r->selected_version=tag;__u64 *counter=tag==READY?&target->word1:&target->word0;r->write_offset=tag==READY?8:0;
  r->write_before=__sync_fetch_and_add(counter,arg);r->write_return=r->write_before+arg;r->writes++;
  __sync_fetch_and_add(&target->sum,r->write_return);__sync_fetch_and_add(&target->calls,1);
  r->access_release_previous=__sync_fetch_and_sub(&target->version,ACTIVE);r->access_released++;return r->write_return;
 }
 return 0;
}
