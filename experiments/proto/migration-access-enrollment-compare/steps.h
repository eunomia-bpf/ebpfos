/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct continuation *c,struct continuation *other,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags) {
 __u64 word=load_word(&s->version),tag=word&3;
 if(op==PARENT) {
  if(tag!=0 && tag!=2) {r->deferred=1;return 16;}
  r->previous=__sync_val_compare_and_swap(&s->version,word,word+4);
  if(r->previous!=word) {r->deferred=1;return 11;}r->acquired=1;
  r->selected_offset=tag==2?8:0;
  __u64 value=__sync_fetch_and_add(tag==2?&s->word1:&s->word0,arg)+arg;r->writes=1;
  store_word(&s->remaining,1);store_word(&s->reservation_active,1);
  store_word(&c->offset,r->selected_offset);store_word(&c->delta,arg+2);store_word(&c->active,1);
  return value;
 }
 if(op==ENROLL) {
  r->active_observed=load_word(&s->reservation_active);
  if(!r->active_observed) {r->deferred=1;return 125;}
  r->enrollment_previous=load_word(&s->remaining);
  if(!r->enrollment_previous) {r->deferred=1;return 125;}
  __u64 offset=load_word(&c->offset),delta=load_word(&c->delta)+2;
  if(flags&HOLD_ENROLL)pause_claim(h,1);
  if(flags&COMPARE_COUNT) {
   r->previous=__sync_val_compare_and_swap(&s->remaining,r->enrollment_previous,r->enrollment_previous+1);
   if(r->previous!=r->enrollment_previous) {
    r->deferred=1;if(flags&HOLD_ENROLL)store_word(&h->done,1);return 11;
   }
  } else r->previous=__sync_fetch_and_add(&s->remaining,1);
  store_word(&other->offset,offset);store_word(&other->delta,delta);store_word(&other->active,1);r->enrolled=1;
  if(flags&HOLD_ENROLL)store_word(&h->done,1);
  return r->previous+1;
 }
 if(op==CONTINUE) {
  r->previous=__sync_val_compare_and_swap(&c->active,1,0);
  if(r->previous!=1) {r->deferred=1;return 125;}
  __u64 offset=load_word(&c->offset),delta=load_word(&c->delta);r->selected_offset=offset;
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
