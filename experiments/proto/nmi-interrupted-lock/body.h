/* SPDX-License-Identifier: GPL-2.0-only */
/* A deliberately nonblocking acquisition fixture, not a blocking-lock lowering. */
static BODY_NOINLINE unsigned gate_inner(__u64 seed,unsigned index,unsigned phase)
{
 volatile __u64 words[16];unsigned i,errors=0,tries=0;
 unsigned budget=index==0?1:index==1?8:64;bool acquired=false;
 struct gate_stats *s=body_stats();struct gate_cell *c=&s->nmi[phase];
 BODY_UNROLL
 for(i=0;i<16;i++)words[i]=seed+32+i;
 /* Retry budgets are explicit fixture inputs. No source loop is truncated. */
 for(i=0;i<budget;i++){
  tries++;
  if(gate_cas(&s->gate,0,1)==0){acquired=true;break;}
 }
 if(acquired){
  c->value_errors+=s->payload!=seed;
  s->payload=seed^GATE_CHANGED;
  c->value_errors+=gate_cas(&s->gate,1,0)!=1;
 }
 BODY_UNROLL
 for(i=0;i<16;i++)errors+=words[i]!=seed+32+i;
 c->calls++;c->acquired+=acquired;c->denied+=!acquired;c->attempts+=tries;
 c->local_errors+=errors;return errors;
}
static BODY_NOINLINE unsigned gate_outer(__u64 seed)
{
 volatile __u64 words[16];unsigned i,errors=0;struct gate_stats *s=body_stats();
 BODY_UNROLL
 for(i=0;i<16;i++)words[i]=seed+i;
 if(gate_cas(&s->gate,0,1)!=0)return 1;
 s->payload=seed;
 gate_fire(0);
 s->held_payload_errors+=s->payload!=seed;
 s->release_errors+=gate_cas(&s->gate,1,0)!=1;
 gate_fire(1);
 errors+=s->payload!=(seed^GATE_CHANGED) || s->gate!=0;
 BODY_UNROLL
 for(i=0;i<16;i++)errors+=words[i]!=seed+i;
 s->outer_calls++;s->outer_errors+=errors;return errors;
}
