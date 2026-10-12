/* SPDX-License-Identifier: GPL-2.0-only */
/* Independent entries use the stable execution/drain/link component. They
 * never call a replaced migration implementation from their manager closure. */
#include "handover_fixture.h"
#define SEC(s) __attribute__((section(s),used))
struct rt_handover_data rt_handover_data;
#ifdef RT_LAYOUT_NATIVE
static long loop(unsigned int count,long (*callback)(unsigned int,void *),void *context,unsigned long flags)
{(void)flags;for(unsigned int i=0;i<count;++i)if(callback(i,context))return i+1;return count;}
#else
static long (*loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long)=(void *)181;
#endif
static long released(unsigned int index,void *opaque)
{(void)index;(void)opaque;return __sync_val_compare_and_swap(&rt_handover_data.released,0,0)!=0;}
int rt_runtime_hold(void)
{
 __sync_lock_test_and_set(&rt_handover_data.waiting,1);
 for(unsigned int i=0;i<16;++i){loop(8388608,released,0,0);
  if(__sync_val_compare_and_swap(&rt_handover_data.released,0,0))return 0;}
 return -110;
}
struct transition { unsigned int slot,from,to; ebpfos_u64 incarnation; int error; };
static long change(unsigned int index,void *opaque)
{
 (void)index;struct transition *ctx=opaque;
 if(ctx->slot>=2){ctx->error=-22;return 1;}
 ctx->error=ebpfos_execution_change(&rt_handover_data.inventory,&rt_handover_data.slots[ctx->slot],
  ctx->incarnation,ctx->from,ctx->to);
 return ctx->error!=-11;
}
SEC("syscall") int rt_handover_worker(const struct rt_handover_request *request)
{
 unsigned int slot=request->slot,operation=request->operation;
 if(slot>=2 || operation>3)return -22;
 struct transition ctx={slot,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING,0,-11};
 if(operation<2){
  long long token=ebpfos_execution_begin_bound(&rt_handover_data.inventory,&rt_handover_data.slots[slot],
    &rt_handover_data.binding,EBPFOS_TASK_SEGMENT);
  if(token<0)return token;
  ctx.incarnation=token;
 }else {ctx.incarnation=request->incarnation;ctx.from=EBPFOS_SAVED_RETURN;}
 loop(8388608,change,&ctx,0);if(ctx.error)return ctx.error;
 ebpfos_u64 version=rt_handover_data.slots[slot].record.code_version;
 long long result;
 if(version==rt_handover_data.providers[0].version)result=rt1_rt_runtime_driver(operation);
 else if(version==rt_handover_data.providers[1].version)result=rt2_rt_runtime_driver(operation);
 else result=(unsigned int)-95;
 ctx.from=EBPFOS_EXECUTING;
 ctx.to=((ebpfos_u64)result>>32)?EBPFOS_SAVED_RETURN:0;
 loop(8388608,change,&ctx,0);
 return ctx.error?ctx.error:(int)(unsigned int)result;
}
SEC("syscall") int rt_handover_manager(const struct rt_handover_request *request)
{
 unsigned int operation=request->operation,slot=request->slot;
 if(operation==0){__sync_lock_test_and_set(&rt_handover_data.released,1);return 0;}
 if(operation==3)return ebpfos_execution_close(&rt_handover_data.inventory,&rt_handover_data.binding);
 if(operation==4){if(slot>1)return -22;return ebpfos_execution_reopen(&rt_handover_data.inventory,&rt_handover_data.binding,rt_handover_data.providers[slot].version);}
 if(operation==6){
  if(slot>1)return -22;
  struct rt_handover_provider *provider=&rt_handover_data.providers[slot];
  ebpfos_link_begin(&rt_handover_data.selection,&rt_handover_data.required,1);
  int error=ebpfos_link_consider(&rt_handover_data.selection,&provider->contract,provider->version);
  return error?error:ebpfos_link_finish(&rt_handover_data.selection);
 }
 if(operation==7)return ebpfos_execution_publish(&rt_handover_data.inventory,&rt_handover_data.binding,&rt_handover_data.scan,&rt_handover_data.selection);
 if(operation==25){__sync_lock_test_and_set(&rt_handover_data.waiting,0);__sync_lock_test_and_set(&rt_handover_data.released,0);return 0;}
 long long generation=ebpfos_execution_snapshot(&rt_handover_data.inventory);if(generation<0)return generation;
 ebpfos_drain_begin(&rt_handover_data.scan,rt_handover_data.binding.code_version,2,generation);
 for(unsigned int i=0;i<2;++i){generation=ebpfos_execution_snapshot(&rt_handover_data.inventory);if(generation<0)return generation;
  int error=ebpfos_drain_consider(&rt_handover_data.scan,&rt_handover_data.slots[i].record,generation);if(error)return error;}
 generation=ebpfos_execution_snapshot(&rt_handover_data.inventory);if(generation<0)return generation;
 return ebpfos_drain_finish(&rt_handover_data.scan,generation);
}
