/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct continuation *c,struct hold_control *h,struct observations *r,unsigned op,__u64 arg,__u64 flags) {
 if(op==RELEASE) {store_word(&h->release,arg);return arg;}
 __u64 word=load_word(&s->version),tag=word & 3;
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
 if(op==CANCEL) {
  __u64 saved=load_word(&c->phase);r->saved_phase=saved;
  if((saved & 7)!=PENDING) {r->deferred=1;return 16;}
  r->previous=__sync_val_compare_and_swap(&c->phase,saved,(saved & ~7ULL)|CANCELLED);
  if(r->previous!=saved) {r->deferred=1;return 11;}
  r->cancel_won=1;r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;return r->previous;
 }
 if(op==CONTINUE) {
  __u64 saved=load_word(&c->phase),offset=load_word(&c->offset),delta=load_word(&c->delta);
  r->saved_phase=saved;r->selected_offset=offset;r->saved_delta=delta;
  if((saved & 7)!=PENDING) {r->deferred=1;return 125;}
  if(offset!=0 && offset!=8) {r->deferred=1;return 22;}
  __u64 *counter=offset==8?&s->word1:&s->word0;
  if(flags & HOLD_BEFORE_CLAIM)pause_claim(h,1);
  r->previous=__sync_val_compare_and_swap(&c->phase,saved,(saved & ~7ULL)|RUNNING);
  if(r->previous!=saved) {r->deferred=1;if(flags & HOLD_BEFORE_CLAIM)store_word(&h->done,1);return 125;}
  r->running_claimed=1;__u64 value=__sync_fetch_and_add(counter,delta)+delta;r->writes=1;
  store_word(&c->completed,1);store_word(&c->phase,(saved & ~7ULL)|DONE);
  r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;
  if(flags & HOLD_BEFORE_CLAIM)store_word(&h->done,1);return value;
 }
 if(op==PARENT || op==WRITE) {
  if(tag!=0 && tag!=2) {r->deferred=1;return 16;}
  r->previous=__sync_val_compare_and_swap(&s->version,word,word+4);
  if(r->previous!=word) {r->deferred=1;return 11;}r->acquired=1;
  if(op==PARENT) {store_word(&c->offset,tag==2?8:0);store_word(&c->delta,arg+2);store_word(&c->phase,(flags & ~7ULL)|PENDING);store_word(&c->completed,0);}
  r->selected_offset=tag==2?8:0;
  __u64 value=__sync_fetch_and_add(tag==2?&s->word1:&s->word0,arg)+arg;r->writes=1;
  if(op==WRITE) {r->count_release_previous=__sync_fetch_and_sub(&s->version,4);r->released=1;}return value;
 }
 return 0;
}
