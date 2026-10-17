/* SPDX-License-Identifier: GPL-2.0-only */
/* Pause after reading an open gate but before acquiring a permit. */
static BODY_NOINLINE unsigned publication_body(__u64 seed,unsigned operation,unsigned pause){
 struct publication_answer *a=body_answer();__u64 seen,observed;
 if(operation==ED_CLOSE){__sync_fetch_and_or(&a->gate,ED_CLOSED);__sync_fetch_and_add(&a->close_calls,1);return 0;}
 if(operation==ED_OPEN){
  if(__sync_val_compare_and_swap(&a->gate,ED_CLOSED,0)!=ED_CLOSED)__sync_fetch_and_add(&a->open_errors,1);
  else __sync_fetch_and_add(&a->open_calls,1);
  return 0;
 }
 if(operation!=ED_CALL)return 0;
 __sync_fetch_and_add(&a->attempts,1);seen=__sync_fetch_and_add(&a->gate,0);
 if(seen&ED_CLOSED){__sync_fetch_and_add(&a->denied_closed,1);return 0;}
 if(seen>=8){__sync_fetch_and_add(&a->denied_contended,1);return 0;}
 volatile __u64 words[4];unsigned i,errors=0;
 BODY_UNROLL
 for(i=0;i<4;i++)words[i]=seed+i;
 a->seen_gate=seen;
 if(pause)entry_race_pause();
 observed=__sync_val_compare_and_swap(&a->gate,seen,seen+1);
 a->cas_observed=observed;a->cas_attempts++;
 BODY_UNROLL
 for(i=0;i<4;i++)errors+=words[i]!=seed+i;
 a->local_errors+=errors;
 if(observed!=seen){__sync_fetch_and_add(&a->denied_contended,1);return 0;}
 __sync_fetch_and_add(&a->admitted,1);
 call_a(seed);call_b(seed+1);a->calls++;
 __sync_fetch_and_sub(&a->gate,1);return 0;
}
