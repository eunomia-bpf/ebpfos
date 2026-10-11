/* SPDX-License-Identifier: GPL-2.0-only */
/* Hold a real object reference across publication or acquire it afterward. */
static BODY_NOINLINE unsigned publication_body(__u64 seed,unsigned operation,unsigned pause){
 struct publication_answer *a=body_answer();__u64 seen,observed;
 if(operation==ED_CLOSE){__sync_fetch_and_or(&a->gate,ED_CLOSED);__sync_fetch_and_add(&a->close_calls,1);return 0;}
 if(operation==ED_OPEN){
  if(__sync_val_compare_and_swap(&a->gate,ED_CLOSED,0)!=ED_CLOSED)__sync_fetch_and_add(&a->open_errors,1);
  else __sync_fetch_and_add(&a->open_calls,1);
  return 0;
 }
 if(operation==ED_INIT){a->object_errors+=object_publish(0);return 0;}
 if(operation==ED_STATE_NEW){a->object_errors+=object_publish(1);return 0;}
 if(operation==ED_CLEANUP){a->object_errors+=object_cleanup();return 0;}
 if(operation!=ED_CALL&&operation!=ED_CALL_LATE)return 0;
 __sync_fetch_and_add(&a->attempts,1);seen=__sync_fetch_and_add(&a->gate,0);
 if(seen&ED_CLOSED){__sync_fetch_and_add(&a->denied_closed,1);return 0;}
 if(seen>=8){__sync_fetch_and_add(&a->denied_contended,1);return 0;}
 volatile __u64 words[4];unsigned i,errors=0;
 BODY_UNROLL
 for(i=0;i<4;i++)words[i]=seed+i;
 a->seen_gate=seen;
 struct referenced_state *reference=0;__u64 sample=0;
#ifdef EARLY_ACQUIRE
 const unsigned late=0;
#elif defined(LATE_ACQUIRE)
 const unsigned late=1;
#else
 const unsigned late=operation==ED_CALL_LATE;
#endif
 if(!late){reference=object_acquire();if(!reference){a->object_errors++;return 0;}a->sampled_id=reference->id;a->object_acquires++;}
 if(pause)entry_object_pause();
 observed=__sync_val_compare_and_swap(&a->gate,seen,seen+1);
 a->cas_observed=observed;a->cas_attempts++;
 BODY_UNROLL
 for(i=0;i<4;i++)errors+=words[i]!=seed+i;
 a->local_errors+=errors;
 if(observed!=seen){if(reference)object_drop(reference);__sync_fetch_and_add(&a->denied_contended,1);return 0;}
 __sync_fetch_and_add(&a->admitted,1);
 if(late){reference=object_acquire();if(!reference){a->object_errors++;__sync_fetch_and_sub(&a->gate,1);return 0;}a->sampled_id=reference->id;a->object_acquires++;}
 sample=reference->value;a->sampled_state=sample;
 call_a(seed^sample);call_b((seed+1)^sample);a->calls++;
 object_drop(reference);__sync_fetch_and_sub(&a->gate,1);return 0;
}
