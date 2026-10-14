/* SPDX-License-Identifier: GPL-2.0-only */
#include "tracing_set.h"
int ebpfos_tracing_set_recover(struct ebpfos_tracing_set *set)
{
 if(!set || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 if(set->state!=EBPFOS_TRACING_SET_RECOVERY)return -16;
 for(unsigned n=0;n<EBPFOS_TRACING_SET_CAPACITY;++n){
  if(!set->applied){set->state=EBPFOS_TRACING_SET_IDLE;return 0;}
  unsigned i=set->applied-1;if(i>=set->count || i>=EBPFOS_TRACING_SET_CAPACITY)return -22;
  int r=ebpfos_tracing_update(&set->bindings[i],set->old_fds[i],set->bindings[i].epoch);
  if(r)return r;
  --set->applied;
 }
 set->state=EBPFOS_TRACING_SET_IDLE;return 0;
}
int ebpfos_tracing_set_update(struct ebpfos_tracing_set *set,const unsigned *next,ebpfos_u64 epoch)
{
 if(!set || !next || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 if(set->state!=EBPFOS_TRACING_SET_IDLE)return -16;
 if(set->epoch!=epoch)return -116;
 if(set->epoch==~(ebpfos_u64)0)return -75;
 for(unsigned i=0;i<EBPFOS_TRACING_SET_CAPACITY;++i)if(i<set->count){
  if(set->bindings[i].state!=EBPFOS_TRACING_BOUND)return -16;
  if(set->bindings[i].epoch>~(ebpfos_u64)0-2)return -75;
  set->old_fds[i]=set->bindings[i].program_fd;
 }
 set->applied=0;set->failure=0;set->state=EBPFOS_TRACING_SET_UPDATING;
 for(unsigned i=0;i<EBPFOS_TRACING_SET_CAPACITY;++i)if(i<set->count){
  int r=ebpfos_tracing_update(&set->bindings[i],next[i],set->bindings[i].epoch);
  if(r){set->failure=r;set->state=EBPFOS_TRACING_SET_RECOVERY;
   return ebpfos_tracing_set_recover(set)?-11:r;
  }
  ++set->applied;
 }
 ++set->epoch;set->applied=0;set->state=EBPFOS_TRACING_SET_IDLE;return 0;
}
