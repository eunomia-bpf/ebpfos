/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct continuation *c,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags) {
 __u64 word=load_word(&s->version),tag=word&3;
 if(op==PARENT) {
  if(tag!=0 && tag!=2) {r->deferred=1;return 16;}
  r->previous=__sync_val_compare_and_swap(&s->version,word,word+4);
  if(r->previous!=word) {r->deferred=1;return 11;}r->acquired=1;
  r->selected_offset=tag==2?8:0;
  store_word(&s->remaining,1);store_word(&s->reservation_active,1);store_word(&s->submission_active,0);
  struct continuation next={r->selected_offset,arg+2,1};r->publication_attempted=1;r->map_status=record_publish(0,&next);
  if(r->map_status) {
   store_word(&s->remaining,0);store_word(&s->reservation_active,0);r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;r->deferred=1;return -r->map_status;
  }
  r->published=1;r->writes=1;
  return __sync_fetch_and_add(tag==2?&s->word1:&s->word0,arg)+arg;
 }
 if(op==ENROLL) {
  if(!c) {r->deferred=1;return 125;}
  r->active_observed=load_word(&s->reservation_active);
  if(!r->active_observed) {r->deferred=1;return 125;}
  r->enrollment_previous=load_word(&s->remaining);
  if(!r->enrollment_previous) {r->deferred=1;return 125;}
  r->previous=__sync_val_compare_and_swap(&s->remaining,r->enrollment_previous,r->enrollment_previous+1);
  if(r->previous!=r->enrollment_previous) {r->deferred=1;return 11;}r->enrolled=1;store_word(&s->submission_active,1);
  struct continuation next={load_word(&c->offset),load_word(&c->delta)+2,1};
  if(flags&CLAIM_BEFORE_HOLD) {
   r->ownership_previous=__sync_val_compare_and_swap(&s->submission_active,1,2);r->ownership_claimed=r->ownership_previous==1;
   if(!r->ownership_claimed) {r->deferred=1;return 125;}
  }
  if(flags&HOLD_PUBLICATION)pause_claim(h,1);
  if((flags&CLAIM_PUBLICATION) && !(flags&CLAIM_BEFORE_HOLD)) {
   r->ownership_previous=__sync_val_compare_and_swap(&s->submission_active,1,2);r->ownership_claimed=r->ownership_previous==1;
   if(!r->ownership_claimed) {r->deferred=1;if(flags&HOLD_PUBLICATION)store_word(&h->done,1);return 125;}
  }
  if(!(flags&CLAIM_PUBLICATION))r->ownership_previous=load_word(&s->submission_active);
  r->publication_attempted=1;r->map_status=record_publish(1,&next);
  if(r->map_status) {
   __u64 expected=(flags&CLEANUP_OLD_STATE)?1:2;
   r->cleanup_ownership_previous=__sync_val_compare_and_swap(&s->submission_active,expected,0);r->cleanup_claimed=r->cleanup_ownership_previous==expected;
   if(r->cleanup_claimed) {
    r->cleanup_previous=__sync_fetch_and_sub(&s->remaining,1);r->cleanup_remaining=r->cleanup_previous-1;
    if(!r->cleanup_remaining && __sync_val_compare_and_swap(&s->reservation_active,1,0)==1) {
     r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;
    }
   } else r->cleanup_remaining=load_word(&s->remaining);
   r->deferred=1;if(flags&HOLD_PUBLICATION)store_word(&h->done,1);return -r->map_status;
  }
  r->published=1;if(flags&HOLD_PUBLICATION)store_word(&h->done,1);return r->previous+1;
 }

 if(op==CANCEL) {
  r->ownership_previous=r->previous=__sync_val_compare_and_swap(&s->submission_active,1,0);
  if(r->previous!=1) {r->deferred=1;return 125;}
  r->ownership_claimed=1;r->cleanup_previous=__sync_fetch_and_sub(&s->remaining,1);r->cleanup_remaining=r->cleanup_previous-1;
  if(!r->cleanup_remaining && __sync_val_compare_and_swap(&s->reservation_active,1,0)==1) {
   r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;
  }
  return 1;
 }
 if(op==CONTINUE) {
  if(!c) {r->deferred=1;return 125;}
  r->previous=__sync_val_compare_and_swap(&c->active,1,0);
  if(r->previous!=1) {r->deferred=1;return 125;}
  __u64 offset=load_word(&c->offset),delta=load_word(&c->delta);r->selected_offset=offset;
  if(offset!=0 && offset!=8) {r->deferred=1;return 22;}
  __u64 value=offset==8?__sync_fetch_and_add(&s->word1,delta)+delta:__sync_fetch_and_add(&s->word0,delta)+delta;r->writes=1;
  if(arg==1)__sync_val_compare_and_swap(&s->submission_active,2,0);
  r->remaining_previous=__sync_fetch_and_sub(&s->remaining,1);
  if(r->remaining_previous==1 && __sync_val_compare_and_swap(&s->reservation_active,1,0)==1) {
   r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;
  }
  return value;
 }
 if(op==CLOSE) {r->previous=__sync_fetch_and_or(&s->version,1);return r->previous;}
 if(op==COPY) {
  if(word!=1) {r->deferred=1;return 16;}
  __u64 a=load_word(&s->word0),b=load_word(&s->word1);store_word(&s->word0,b);store_word(&s->word1,a);
  r->previous=__sync_lock_test_and_set(&s->version,2);return r->previous;
 }
 if(op==READ) {
  if(word!=0 && word!=2) {r->deferred=1;return 16;}
  return (tag==2?load_word(&s->word1):load_word(&s->word0))+arg;
 }
 if(op==RELEASE) {store_word(&h->release,arg);return arg;}
 return 0;
}
