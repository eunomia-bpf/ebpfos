/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 load_word(__u64 *p) {return __sync_fetch_and_add(p,0);}
static __attribute__((always_inline)) inline void store_word(__u64 *p,__u64 v) {__sync_lock_test_and_set(p,v);}
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct continuation *c,struct continuation *other,struct observations *r,unsigned op,__u64 arg,__u64 flags) {
 __u64 word=load_word(&s->version),tag=word & 3;
 if(op==PARENT || op==WRITE) {
  if(tag!=0 && tag!=2) {r->deferred=1;return 16;}
  r->previous=__sync_val_compare_and_swap(&s->version,word,word+4);
  if(r->previous!=word) {r->deferred=1;return 11;}r->acquired=1;
  r->selected_offset=tag==2?8:0;
  __u64 value=__sync_fetch_and_add(tag==2?&s->word1:&s->word0,arg)+arg;r->writes=1;
  if(op==PARENT) {
   store_word(&s->remaining,1);store_word(&s->enroll_before,!!(flags & ENROLL_BEFORE));store_word(&s->reservation_active,1);
   store_word(&c->offset,r->selected_offset);store_word(&c->delta,arg+2);store_word(&c->active,1);
  } else {r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;}
  return value;
 }
 if(op==CONTINUE) {
  r->previous=__sync_val_compare_and_swap(&c->active,1,0);
  if(r->previous!=1) {r->deferred=1;return 125;}
  __u64 offset=load_word(&c->offset),delta=load_word(&c->delta);r->selected_offset=offset;
  if(offset!=0 && offset!=8) {r->deferred=1;return 22;}
  if((flags & SPAWN) && load_word(&s->enroll_before)) {
   r->enrollment_previous=__sync_fetch_and_add(&s->remaining,1);r->enrolled=1;
   store_word(&other->offset,offset);store_word(&other->delta,delta+2);store_word(&other->active,1);
  }
  __u64 value=offset==8?__sync_fetch_and_add(&s->word1,delta)+delta:__sync_fetch_and_add(&s->word0,delta)+delta;r->writes=1;
  r->remaining_previous=__sync_fetch_and_sub(&s->remaining,1);
  if(r->remaining_previous==1 && __sync_val_compare_and_swap(&s->reservation_active,1,0)==1) {
   r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;
  }
  if((flags & SPAWN) && !load_word(&s->enroll_before)) {
   r->enrollment_previous=__sync_fetch_and_add(&s->remaining,1);r->enrolled=1;
   store_word(&other->offset,offset);store_word(&other->delta,delta+2);store_word(&other->active,1);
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
 return 0;
}
