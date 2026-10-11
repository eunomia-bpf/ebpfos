/* SPDX-License-Identifier: GPL-2.0-only */
static __attribute__((always_inline)) inline __u64 load_word(__u64 *p) { return __sync_fetch_and_add(p,0); }
static __attribute__((always_inline)) inline __u64 step(struct shared_state *s,struct continuation *c,struct observations *r,unsigned op,__u64 arg,__u64 transfer) {
 __u64 word=load_word(&s->version),tag=word & 3;
 if(op==CLOSE) {r->previous=__sync_fetch_and_or(&s->version,BUSY);return r->previous;}
 if(op==COPY) {
  if(word!=BUSY) {r->deferred=1;return 16;}
  __u64 a=load_word(&s->word0),b=load_word(&s->word1);
  __sync_lock_test_and_set(&s->word0,b);__sync_lock_test_and_set(&s->word1,a);
  r->previous=__sync_lock_test_and_set(&s->version,READY);return r->previous;
 }
 if(op==READ) {
  if(word!=ORIGINAL && word!=READY) {r->deferred=1;return 16;}
  return (tag==READY?load_word(&s->word1):load_word(&s->word0))+arg;
 }
 if(op==PARENT || op==WRITE || (op==CONTINUE && !c->token)) {
  if(tag!=ORIGINAL && tag!=READY) {r->deferred=1;return 16;}
  r->previous=__sync_val_compare_and_swap(&s->version,word,word+ACTIVE);
  if(r->previous!=word) {r->deferred=1;return 11;}r->acquired=1;
 }
 if(op==PARENT) {
  c->offset=tag==READY?8:0;c->delta=arg+2;c->token=transfer;c->completed=0;
  __u64 value=__sync_fetch_and_add(tag==READY?&s->word1:&s->word0,arg)+arg;r->writes=1;
  if(!transfer) {r->previous=__sync_fetch_and_sub(&s->version,ACTIVE);r->released=1;}
  return value;
 }
 if(op==CONTINUE) {
  // Only 0 or 8 is accepted. No stored pointer and no pointer/NULL select.
  if(c->offset!=0 && c->offset!=8) {r->deferred=1;return 22;}
  __u64 value=c->offset==8?__sync_fetch_and_add(&s->word1,c->delta)+c->delta:__sync_fetch_and_add(&s->word0,c->delta)+c->delta;
  r->writes=1;c->completed=1;c->token=0;
  r->previous=__sync_fetch_and_sub(&s->version,ACTIVE);r->released=1;return value;
 }
 if(op==WRITE) {
  __u64 value=__sync_fetch_and_add(tag==READY?&s->word1:&s->word0,arg)+arg;r->writes=1;
  r->previous=__sync_fetch_and_sub(&s->version,ACTIVE);r->released=1;return value;
 }
 return 0;
}
