/* SPDX-License-Identifier: GPL-2.0-only */
#include "vm_fixture.h"
#define SEC(s) __attribute__((section(s),used))
struct rt_vm_data rt_vm_data;
struct boundary {unsigned int slot;ebpfos_u64 nonce;int result;
#ifdef RT_VM_BOUND_DISPATCH
 unsigned int queued,index;ebpfos_u64 acceptance,claimant;
#endif
};
static long enter(unsigned int unused,void *opaque)
{
 (void)unused;struct boundary *ctx=opaque;
 unsigned int slot=ctx->slot;
 if(slot>=RT_VM_SLOTS){ctx->result=-22;return 1;}
 if(!ctx->nonce){
  long long nonce;
#ifdef RT_VM_BOUND_DISPATCH
  if(ctx->queued){
   unsigned int index=ctx->index;
   if(index>=RT_VM_ARRIVAL_SLOTS){ctx->result=-22;return 1;}
   struct ebpfos_arrival_entry entry={ctx->acceptance,EBPFOS_TASK_SEGMENT};
   nonce=ebpfos_arrival_begin_bound(&rt_vm_data.inventory,&rt_vm_data.slots[slot],&rt_vm_data.binding,&rt_vm_data.arrivals[index],&entry);
   if(nonce>0){ctx->claimant=nonce;nonce=rt_vm_data.slots[slot].incarnation;}
  }else
#endif
  nonce=ebpfos_execution_begin_bound(&rt_vm_data.inventory,&rt_vm_data.slots[slot],&rt_vm_data.binding,EBPFOS_TASK_SEGMENT);
  if(nonce==-11 && !__sync_val_compare_and_swap(&rt_vm_data.binding.closed,0,0))return 0;
  if(nonce<0){ctx->result=nonce;return 1;}ctx->nonce=nonce;
 }
 ctx->result=ebpfos_execution_change(&rt_vm_data.inventory,&rt_vm_data.slots[slot],ctx->nonce,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING);
 return ctx->result!=-11;
}
static long leave(unsigned int unused,void *opaque)
{
 (void)unused;struct boundary *ctx=opaque;
 if(ctx->slot>=RT_VM_SLOTS){ctx->result=-22;return 1;}
 ctx->result=ebpfos_execution_change(&rt_vm_data.inventory,&rt_vm_data.slots[ctx->slot],ctx->nonce,EBPFOS_EXECUTING,0);
 return ctx->result!=-11;
}
#ifdef RT_VM_ARRIVALS
struct arrival_command { unsigned int index,complete;ebpfos_u64 token;long long result; };
static long arrival_transition(unsigned int unused,void *opaque)
{
 (void)unused;struct arrival_command *command=opaque;
 if(command->index>=RT_VM_ARRIVAL_SLOTS){command->result=-22;return 1;}
 struct ebpfos_arrival_record *record=&rt_vm_data.arrivals[command->index];
 command->result=command->complete?
  ebpfos_arrival_complete(&rt_vm_data.inventory,record,command->token):
  ebpfos_arrival_claim(&rt_vm_data.inventory,record,command->token);
 return command->result!=-11;
}
#endif
static long released(unsigned int unused,void *opaque)
{ (void)unused;unsigned int slot=*(unsigned int *)opaque;if(slot>=RT_VM_SLOTS)return 1;return __sync_val_compare_and_swap(&rt_vm_data.released[slot],0,0)!=0; }
#ifdef RT_VM_NATIVE
static long fixture_loop(unsigned int count,long (*callback)(unsigned int,void *),void *context,unsigned long flags)
{ (void)flags;for(unsigned int i=0;i<count;++i)if(callback(i,context))return i+1;return count; }
#else
static long (*fixture_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long)=(void *)181;
#endif
int rt_vm_hold(unsigned int slot)
{
 if(slot>=RT_VM_SLOTS)return -22;
 __sync_fetch_and_add(&rt_vm_data.waiting,1);
 for(unsigned int round=0;round<16;++round){
  fixture_loop(8388608,released,&slot,0);
  if(slot>=RT_VM_SLOTS)return -22;
  if(__sync_val_compare_and_swap(&rt_vm_data.released[slot],0,0))return 0;
 }return -110;
}
SEC("syscall") int rt_vm_worker(const struct rt_vm_request *request)
{
 if(request->slot>=RT_VM_SLOTS)return -22;
#ifdef RT_VM_ARRIVALS
 unsigned int queued=request->operation==20,index=request->pad;
 if(queued && index>=RT_VM_ARRIVAL_SLOTS)return -22;
#endif
 struct boundary ctx={request->slot,0,-11};
#ifdef RT_VM_BOUND_DISPATCH
 ctx.queued=queued;ctx.index=index;ctx.acceptance=request->pages;
#endif
 fixture_loop(8388608,enter,&ctx,0);
 if(ctx.result)return ctx.result;
 ebpfos_u64 version=rt_vm_data.slots[ctx.slot].record.code_version;
 int result;
#ifdef RT_VM_ARRIVALS
 struct arrival_command command={index,0,0,-11};
 struct rt_vm_request retained;
 const struct rt_vm_request *input=request;
 if(queued){
#ifdef RT_VM_BOUND_DISPATCH
  command.result=ctx.claimant;
#else
  command.token=rt_vm_data.arrivals[index].acceptance;
  fixture_loop(8388608,arrival_transition,&command,0);
#endif
  if(command.result<0){result=command.result;goto completed;}
  if(command.index>=RT_VM_ARRIVAL_SLOTS){result=-22;goto completed;}
  struct ebpfos_arrival_record *record=&rt_vm_data.arrivals[command.index];
  retained=(struct rt_vm_request){0,ctx.slot,request->hold,0,record->arguments.first,(long long)record->arguments.second};
  input=&retained;
 }
 result=version==rt_vm_data.providers[0].version?rt_vm_segment_v1(input):
  version==rt_vm_data.providers[1].version?rt_vm_segment_v2(input):-116;
 if(queued){command.complete=1;command.token=command.result;command.result=-11;
  fixture_loop(8388608,arrival_transition,&command,0);if(command.result)result=command.result;}
completed:
#else
 result=version==rt_vm_data.providers[0].version?rt_vm_segment_v1(request):
  version==rt_vm_data.providers[1].version?rt_vm_segment_v2(request):-116;
#endif
 ctx.result=-11;fixture_loop(8388608,leave,&ctx,0);return ctx.result?ctx.result:result;
}
SEC("syscall") int rt_vm_manager(const struct rt_vm_request *request)
{
#ifdef RT_VM_ARRIVALS
 if(request->operation==12){
  unsigned int index=request->pad;
  if(index>=RT_VM_ARRIVAL_SLOTS || request->pages<1 || request->pages>4096)return -22;
  struct ebpfos_arrival_arguments arguments={request->flags,(ebpfos_u64)request->pages};
  return ebpfos_arrival_accept(&rt_vm_data.inventory,&rt_vm_data.arrivals[index],request->hold,&arguments);
 }
 if(request->operation==13){
  unsigned int index=request->pad;if(index>=RT_VM_ARRIVAL_SLOTS)return -22;
  return ebpfos_arrival_complete(&rt_vm_data.inventory,&rt_vm_data.arrivals[index],request->pages);
 }
 if(request->operation==14){
  unsigned int index=request->pad;if(index>=RT_VM_ARRIVAL_SLOTS)return -22;
  return ebpfos_arrival_claim(&rt_vm_data.inventory,&rt_vm_data.arrivals[index],request->pages);
 }
#endif
 if(request->operation==0){
  if(request->slot>=RT_VM_SLOTS)return -22;
  __sync_lock_test_and_set(&rt_vm_data.released[request->slot],1);return 0;
 }
 if(request->operation==3)return ebpfos_execution_close(&rt_vm_data.inventory,&rt_vm_data.binding);
 if(request->operation==4)return ebpfos_execution_reopen(&rt_vm_data.inventory,&rt_vm_data.binding,rt_vm_data.binding.code_version);
 if(request->operation==6){
  unsigned int slot=request->slot;
  if(slot>1)return -22;struct rt_vm_provider *provider=&rt_vm_data.providers[slot];
  ebpfos_link_begin(&rt_vm_data.selection,&rt_vm_data.required,1);
  int error=ebpfos_link_consider(&rt_vm_data.selection,&provider->contract,provider->version);
  if(error)return error;
  error=ebpfos_link_finish(&rt_vm_data.selection);
#ifdef RT_VM_EFFECTS
  if(error)return error;
  struct ebpfos_effect_ledger *ledger=&rt_vm_data.ledgers[slot];
  error=ebpfos_effect_begin(ledger,provider->version,2);
  for(unsigned int i=0;i<2 && !error;++i)
   error=ebpfos_effect_record(ledger,&rt_vm_data.exports,i,provider->version);
#endif
  return error;
 }
#ifdef RT_VM_EFFECTS
 if(request->operation==7){
  if(rt_vm_data.selection.selected<41 || rt_vm_data.selection.selected>42)return -22;
  return ebpfos_execution_publish_effects(&rt_vm_data.inventory,&rt_vm_data.binding,&rt_vm_data.scan,&rt_vm_data.selection,
   &rt_vm_data.ledgers[rt_vm_data.selection.selected-41],&rt_vm_data.exports);
 }
 if(request->operation==9){
  if(request->slot>1)return -22;
  /* Fault at the second prepared predecessor: application of the first
   * registration must be reversed by the compiled publication operation. */
  rt_vm_data.ledgers[request->slot].records[1].before.target^=1;return 0;
 }
 if(request->operation==10){
  rt_vm_data.exports.cells[1].target^=1;return 0;
 }
 if(request->operation==11){
  if(request->slot>1)return -22;
  return ebpfos_execution_remove_effects(&rt_vm_data.inventory,&rt_vm_data.binding,&rt_vm_data.scan,
   &rt_vm_data.ledgers[request->slot],&rt_vm_data.exports);
 }
#else
 if(request->operation==7)return ebpfos_execution_publish(&rt_vm_data.inventory,&rt_vm_data.binding,&rt_vm_data.scan,&rt_vm_data.selection);
#endif
 if(request->operation==8){
  rt_vm_data.waiting=0;for(unsigned int i=0;i<RT_VM_SLOTS;++i)rt_vm_data.released[i]=0;return 0;
 }
 if(request->operation!=1)return -22;
 long long generation=ebpfos_execution_snapshot(&rt_vm_data.inventory);if(generation<0)return generation;
 int error=
#ifdef RT_VM_EFFECTS
  rt_vm_data.binding.code_version==0?
  ebpfos_drain_begin_absent(&rt_vm_data.scan,RT_VM_SLOTS,generation):
#endif
  ebpfos_drain_begin(&rt_vm_data.scan,rt_vm_data.binding.code_version,RT_VM_SLOTS,generation);
 for(unsigned int i=0;i<RT_VM_SLOTS && !error;++i){
  generation=ebpfos_execution_snapshot(&rt_vm_data.inventory);if(generation<0)return generation;
  error=ebpfos_drain_consider(&rt_vm_data.scan,&rt_vm_data.slots[i].record,generation);
 }
 generation=ebpfos_execution_snapshot(&rt_vm_data.inventory);if(generation<0)return generation;
 return error?error:ebpfos_drain_finish(&rt_vm_data.scan,generation);
}
char rt_vm_license[] SEC("license")="GPL";
