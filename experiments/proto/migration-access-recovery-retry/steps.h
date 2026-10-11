/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct continuation *c,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags,unsigned key) {
 __u64 word=load_word(&s->version),tag=word&3;
 if(op==PARENT) {
  if(tag!=0 && tag!=2) {r->deferred=1;return 16;}
  r->previous=__sync_val_compare_and_swap(&s->version,word,word+4);
  if(r->previous!=word) {r->deferred=1;return 11;}r->acquired=1;r->selected_offset=tag==2?8:0;
  store_word(&s->remaining,1);store_word(&s->reservation_active,1);
  struct continuation next={r->selected_offset,arg+2,1};r->publication_attempted=1;r->map_status=record_publish(0,&next,0);
  if(r->map_status) {
   store_word(&s->remaining,0);store_word(&s->reservation_active,0);r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;r->deferred=1;return -r->map_status;
  }
  r->published=1;r->writes=1;return __sync_fetch_and_add(tag==2?&s->word1:&s->word0,arg)+arg;
 }
 if(op==ENROLL) {
  if(!c) {r->deferred=1;return 125;}
  r->active_observed=load_word(&s->reservation_active);if(!r->active_observed) {r->deferred=1;return 125;}
  r->enrollment_previous=load_word(&s->remaining);if(!r->enrollment_previous) {r->deferred=1;return 125;}
  r->payload_claim_previous=__sync_val_compare_and_swap(&c->active,1,2);
  if(r->payload_claim_previous!=1) {r->deferred=1;return 125;}
  r->payload_claimed=1;record_claim(key,c);
  struct continuation saved={load_word(&c->offset),load_word(&c->delta),2};
  struct continuation next={saved.offset,saved.delta+2,2};
  r->previous=__sync_val_compare_and_swap(&s->remaining,r->enrollment_previous,r->enrollment_previous+1);
  if(r->previous!=r->enrollment_previous) {
   r->payload_release_previous=__sync_val_compare_and_swap(&c->active,2,1);
   if(r->payload_release_previous==2) {r->payload_released=1;record_claim(key,c);}
   r->deferred=1;return 11;
  }
  r->enrolled=1;r->publication_slot=arg;r->publication_attempted=1;
  store_word(&s->saved_offset,saved.offset);store_word(&s->saved_delta,saved.delta);store_word(&s->saved_valid,1);
  r->map_status=record_publish((unsigned)r->publication_slot,&next,1);
  if(!r->map_status) {r->published=1;return load_word(&s->remaining);}
  pause_claim(h,1);
  r->restoration_attempted=1;
  r->restoration_status=record_restore((unsigned)r->publication_slot,&saved,1);
  if(r->restoration_status)r->restore_refused=1;
  else {
   r->payload_release_previous=__sync_val_compare_and_swap(&c->active,2,1);
   if(r->payload_release_previous==2) {r->payload_released=1;record_claim(key,c);}
  }
  r->cleanup_previous=__sync_fetch_and_sub(&s->remaining,1);r->cleanup_remaining=r->cleanup_previous-1;
  if(r->cleanup_previous==1 && __sync_val_compare_and_swap(&s->reservation_active,1,0)==1) {
   r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;
  }
  store_word(&h->done,1);r->deferred=1;
  return r->restore_refused?-r->restoration_status:-r->map_status;
 }
 if(op==RECOVER) {
  if(!c) {r->deferred=1;return 125;}
  r->previous=__sync_val_compare_and_swap(&c->active,2,3);r->payload_claim_previous=r->previous;
  if(r->previous!=2) {r->deferred=1;return 125;}
  r->payload_claimed=1;record_claim(key,c);
  if((flags&USE_SAVED) && !load_word(&s->saved_valid)) {r->deferred=1;return 125;}
  struct continuation saved={(flags&USE_SAVED)?load_word(&s->saved_offset):load_word(&c->offset),(flags&USE_SAVED)?load_word(&s->saved_delta):load_word(&c->delta),3};
  r->selected_offset=saved.offset;r->observed_delta=saved.delta;r->restoration_attempted=1;
  r->restoration_status=record_restore(key,&saved,(flags&FAIL_RECOVERY)?1:0);
  if(r->restoration_status) {
   if(flags&RETURN_FOR_RETRY) {
    r->payload_release_previous=__sync_val_compare_and_swap(&c->active,3,2);
    if(r->payload_release_previous==3) {r->payload_released=1;record_claim(key,c);}
   }
   r->restore_refused=1;r->deferred=1;return -r->restoration_status;
  }
  store_word(&s->saved_valid,0);
  r->payload_release_previous=__sync_val_compare_and_swap(&c->active,3,1);
  if(r->payload_release_previous==3) {r->payload_released=1;record_claim(key,c);}
  return load_word(&s->remaining);
 }
 if(op==CONTINUE) {
  if(!c) {r->deferred=1;return 125;}
  r->previous=__sync_val_compare_and_swap(&c->active,1,0);if(r->previous!=1) {r->deferred=1;return 125;}
  record_claim(key,c);
  __u64 offset=load_word(&c->offset),delta=load_word(&c->delta);
  r->selected_offset=offset;r->observed_delta=delta;
  if(offset!=0 && offset!=8) {r->deferred=1;return 22;}
  __u64 value=offset==8?__sync_fetch_and_add(&s->word1,delta)+delta:__sync_fetch_and_add(&s->word0,delta)+delta;r->writes=1;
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
