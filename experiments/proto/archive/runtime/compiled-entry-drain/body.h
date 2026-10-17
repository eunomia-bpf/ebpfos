/* SPDX-License-Identifier: GPL-2.0-only */
/* Nonblocking diagnostic entry gate; denied entries execute neither helper. */
static BODY_NOINLINE unsigned publication_body(__u64 seed,unsigned operation,unsigned pause){
 struct publication_answer *a=body_answer();__u64 seen;
 if(operation==ED_CLOSE){__sync_fetch_and_or(&a->gate,ED_CLOSED);__sync_fetch_and_add(&a->close_calls,1);return 0;}
 if(operation==ED_OPEN){
  if(__sync_val_compare_and_swap(&a->gate,ED_CLOSED,0)!=ED_CLOSED)__sync_fetch_and_add(&a->open_errors,1);
  else __sync_fetch_and_add(&a->open_calls,1);
  return 0;
 }
 if(operation!=ED_CALL)return 0;
 __sync_fetch_and_add(&a->attempts,1);seen=__sync_fetch_and_add(&a->gate,0);
 if(seen&ED_CLOSED){__sync_fetch_and_add(&a->denied_closed,1);return 0;}
 /* A finite fixture capacity prevents count overflow into the closed bit. */
 if(seen>=8||__sync_val_compare_and_swap(&a->gate,seen,seen+1)!=seen){__sync_fetch_and_add(&a->denied_contended,1);return 0;}
 __sync_fetch_and_add(&a->admitted,1);
 volatile __u64 words[4];unsigned i,errors=0;
 BODY_UNROLL
 for(i=0;i<4;i++)words[i]=seed+i;
 if(pause)entry_drain_pause();
 call_a(seed);call_b(seed+1);
 BODY_UNROLL
 for(i=0;i<4;i++)errors+=words[i]!=seed+i;
 a->local_errors+=errors;a->calls++;
 __sync_fetch_and_sub(&a->gate,1);return 0;
}
