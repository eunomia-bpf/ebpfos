/* SPDX-License-Identifier: GPL-2.0-only */
#include "tracing_set.h"
__attribute__((noinline))
int ebpfos_tracing_set_recover_step(struct ebpfos_tracing_set *set)
{
 if(!set || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 unsigned binding=set->state==EBPFOS_TRACING_SET_BIND_RECOVERY;
 if(set->state!=EBPFOS_TRACING_SET_RECOVERY && !binding)return -16;
 if(!set->applied){set->state=binding?EBPFOS_TRACING_SET_ABSENT:EBPFOS_TRACING_SET_IDLE;return 0;}
 unsigned i=set->applied-1;if(i>=set->count || i>=EBPFOS_TRACING_SET_CAPACITY)return -22;
 int r=binding?ebpfos_tracing_remove(&set->bindings[i],set->bindings[i].epoch):
  ebpfos_tracing_update(&set->bindings[i],set->old_fds[i],set->bindings[i].epoch);
 if(r)return r;
 --set->applied;
 if(set->applied)return 1;
 set->state=binding?EBPFOS_TRACING_SET_ABSENT:EBPFOS_TRACING_SET_IDLE;return 0;
}
int ebpfos_tracing_set_recover(struct ebpfos_tracing_set *set)
{
 int r=1;
 for(unsigned n=0;n<EBPFOS_TRACING_SET_CAPACITY;++n){
  r=ebpfos_tracing_set_recover_step(set);if(r<=0)break;
 }
 return r;
}

int ebpfos_tracing_set_remove_begin(struct ebpfos_tracing_set *set,ebpfos_u64 epoch)
{
 if(!set || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 if(set->epoch!=epoch)return -116;
 if(set->state!=EBPFOS_TRACING_SET_IDLE)return -16;
 if(set->epoch==~(ebpfos_u64)0)return -75;
 for(unsigned i=0;i<EBPFOS_TRACING_SET_CAPACITY;++i)if(i<set->count)
  if(set->bindings[i].state!=EBPFOS_TRACING_BOUND)return -16;
 set->applied=0;set->failure=0;set->state=EBPFOS_TRACING_SET_REMOVING;
 return 0;
}

int ebpfos_tracing_set_remove_step(struct ebpfos_tracing_set *set,ebpfos_u64 epoch)
{
 if(!set || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 if(set->epoch!=epoch)return -116;
 if(set->state!=EBPFOS_TRACING_SET_REMOVING)return -16;
 if(set->applied>=set->count)return -22;
 unsigned i=set->count-1-set->applied;
 if(i>=EBPFOS_TRACING_SET_CAPACITY)return -22;
 int r=ebpfos_tracing_remove(&set->bindings[i],set->bindings[i].epoch);
 if(r){set->failure=r;return r;}
 set->old_fds[i]=0;set->failure=0;++set->applied;
 if(set->applied==set->count){
  ++set->epoch;set->applied=0;set->state=EBPFOS_TRACING_SET_ABSENT;
 }
 return 0;
}

int ebpfos_tracing_set_bind(struct ebpfos_tracing_set *set,const unsigned *programs,
 unsigned type,ebpfos_u64 epoch)
{
 if(!set || !programs || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 if(set->epoch!=epoch)return -116;
 if(set->state!=EBPFOS_TRACING_SET_ABSENT)return -16;
 if(set->epoch==~(ebpfos_u64)0)return -75;
 for(unsigned i=0;i<EBPFOS_TRACING_SET_CAPACITY;++i)if(i<set->count){
  if(set->bindings[i].state!=EBPFOS_TRACING_EMPTY)return -16;
  if(set->bindings[i].epoch==~(ebpfos_u64)0)return -75;
 }
 set->applied=0;set->failure=0;set->state=EBPFOS_TRACING_SET_BINDING;
 for(unsigned i=0;i<EBPFOS_TRACING_SET_CAPACITY;++i)if(i<set->count){
  int r=ebpfos_tracing_bind(&set->bindings[i],programs[i],type);
  if(r<0){
   set->failure=r;set->state=EBPFOS_TRACING_SET_BIND_RECOVERY;
   return ebpfos_tracing_set_recover(set)?-11:r;
  }
  ++set->applied;
 }
 ++set->epoch;set->applied=0;set->state=EBPFOS_TRACING_SET_IDLE;
 return 0;
}
int ebpfos_tracing_set_update_begin(struct ebpfos_tracing_set *set,const unsigned *next,ebpfos_u64 epoch)
{
 if(!set || !next || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 if(set->state!=EBPFOS_TRACING_SET_IDLE)return -16;
 if(set->epoch!=epoch)return -116;
 if(set->epoch==~(ebpfos_u64)0)return -75;
 if(set->update_token==~(ebpfos_u64)0)return -75;
 /* Validate every binding before changing the retained transaction. */
 for(unsigned i=0;i<EBPFOS_TRACING_SET_CAPACITY;++i)if(i<set->count){
  if(set->bindings[i].state!=EBPFOS_TRACING_BOUND)return -16;
  if(set->bindings[i].epoch>~(ebpfos_u64)0-2)return -75;
 }
 for(unsigned i=0;i<EBPFOS_TRACING_SET_CAPACITY;++i)if(i<set->count){
  set->old_fds[i]=set->bindings[i].program_fd;
  set->next_fds[i]=next[i];
 }
 ++set->update_token;
 set->applied=0;set->failure=0;set->state=EBPFOS_TRACING_SET_UPDATING;
 return 0;
}
/* Keep the syscall-attribute frame out of the synchronous caller's frame:
 * its failure path also calls recovery, which needs its own attribute frame. */
__attribute__((noinline))
int ebpfos_tracing_set_update_step(struct ebpfos_tracing_set *set,ebpfos_u64 token)
{
 if(!set || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 if(set->update_token!=token)return -116;
 if(set->state!=EBPFOS_TRACING_SET_UPDATING)return -16;
 unsigned i=set->applied;
 if(i>=set->count || i>=EBPFOS_TRACING_SET_CAPACITY)return -22;
 int r=ebpfos_tracing_update(&set->bindings[i],set->next_fds[i],set->bindings[i].epoch);
 if(r){set->failure=r;set->state=EBPFOS_TRACING_SET_RECOVERY;return r;}
 ++set->applied;
 if(set->applied<set->count)return 1;
 ++set->epoch;set->applied=0;set->state=EBPFOS_TRACING_SET_IDLE;return 0;
}
int ebpfos_tracing_set_update_recover(struct ebpfos_tracing_set *set,ebpfos_u64 token)
{
 if(!set)return -22;
 if(set->update_token!=token)return -116;
 if(set->state!=EBPFOS_TRACING_SET_RECOVERY)return -16;
 return ebpfos_tracing_set_recover(set);
}
int ebpfos_tracing_set_update_cancel(struct ebpfos_tracing_set *set,ebpfos_u64 token)
{
 if(!set || !set->count || set->count>EBPFOS_TRACING_SET_CAPACITY)return -22;
 if(set->update_token!=token)return -116;
 if(set->state!=EBPFOS_TRACING_SET_UPDATING)return -16;
 set->failure=-125;set->state=EBPFOS_TRACING_SET_RECOVERY;return 0;
}
int ebpfos_tracing_set_update_recover_step(struct ebpfos_tracing_set *set,ebpfos_u64 token)
{
 if(!set)return -22;
 if(set->update_token!=token)return -116;
 if(set->state!=EBPFOS_TRACING_SET_RECOVERY)return -16;
 return ebpfos_tracing_set_recover_step(set);
}
int ebpfos_tracing_set_update(struct ebpfos_tracing_set *set,const unsigned *next,ebpfos_u64 epoch)
{
 if(!set)return -22;
 int r=ebpfos_tracing_set_update_begin(set,next,epoch);
 if(r)return r;
 for(unsigned i=0;i<EBPFOS_TRACING_SET_CAPACITY;++i){
  r=ebpfos_tracing_set_update_step(set,set->update_token);
  if(r<=0)break;
 }
 if(r<0)return ebpfos_tracing_set_update_recover(set,set->update_token)?-11:r;
 return r;
}
