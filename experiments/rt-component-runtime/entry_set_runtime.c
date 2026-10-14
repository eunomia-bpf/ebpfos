/* SPDX-License-Identifier: GPL-2.0-only */
/* Independent compiled handover: no call or data relocation into the runtime
 * program being replaced. Stable metadata and descriptor ownership live here. */
#include "entry_set_runtime.h"
#ifndef RT_OWNER_VARIANT
#define RT_OWNER_VARIANT 1
#endif
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_OWNER_VARIANT==2
extern struct rt_runtime_owner rt_runtime_owner;
#else
struct rt_runtime_owner rt_runtime_owner;
#endif
#ifdef RT_OWNER_REPLY_TEST
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_OWNER_VARIANT==2
extern volatile struct rt_owner_reply_hold rt_owner_reply_hold;
#else
volatile struct rt_owner_reply_hold rt_owner_reply_hold __attribute__((section(".data.reply.hold")))={0};
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define reply_loop rt_reference_native_loop
#else
static long (*reply_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
static long reply_wait(unsigned int ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_owner_reply_hold.stop,0,0))return 1;
 return 0;
}
static void reply_hold(const struct rt_runtime_request *request)
{
 if(request->operation!=RT_RUNTIME_ENTER || request->index!=1 || __sync_val_compare_and_swap(&rt_owner_reply_hold.armed,1,0)!=1)return;
 __sync_val_compare_and_swap(&rt_owner_reply_hold.entered,0,1);reply_loop(8388608,reply_wait,(void *)0,0);
 if(!__sync_val_compare_and_swap(&rt_owner_reply_hold.stop,0,0))rt_owner_reply_hold.timed_out=1;
}
#endif
__attribute__((section("syscall"),used)) int rt_runtime_manager(struct rt_runtime_request *request)
{
 if(!request || request->index>1)return -22;
#ifdef RT_OWNER_HANDOVER
 request->before=RT_OWNER_VARIANT;
#endif
 struct rt_runtime_owner *data=&rt_runtime_owner;
#ifdef RT_OWNER_EFFECTS
 struct ebpfos_program_registration *registration=&data->references[request->index].registration;
 struct ebpfos_program_reference *reference=&registration->reference;
#else
 struct ebpfos_program_reference *reference=&data->references[request->index];
#endif
 long long result=-22;
 switch(request->operation){
#ifdef RT_OWNER_ARRIVALS
#ifdef RT_OWNER_ARRIVAL_TRIPLET
#define RT_ARRIVAL_BASE(index) (&data->arrivals[index].base)
#else
#define RT_ARRIVAL_BASE(index) (&data->arrivals[index])
#endif
 case RT_RUNTIME_ARR_ACCEPT:{
#ifdef RT_OWNER_ARRIVAL_TRIPLET
  struct ebpfos_arrival_triplet_arguments arguments={.base={request->first,request->second},.third=request->third};
  result=ebpfos_arrival_accept_triplet(&data->inventory,&data->arrivals[request->index],request->operation_id,&arguments);
#else
  struct ebpfos_arrival_arguments arguments={.first=request->first,.second=request->second};
  result=ebpfos_arrival_accept(&data->inventory,&data->arrivals[request->index],request->operation_id,&arguments);
#endif
  break;
 }
 case RT_RUNTIME_ARR_BEGIN:{
  struct ebpfos_registered_arrival_entry entry=request->dispatch;
  entry.acceptance=request->expected;entry.selection.slot=request->index;entry.selection.kind=EBPFOS_TASK_SEGMENT;
  result=ebpfos_arrival_begin_registered(&data->domain,&data->slots[request->index],&data->registry,RT_ARRIVAL_BASE(request->index),&entry);
  if(result>0)request->dispatch=entry;break;
 }
 case RT_RUNTIME_ARR_DEFER:result=ebpfos_arrival_defer_bound(&data->inventory,&data->slots[request->index],RT_ARRIVAL_BASE(request->index),request->expected);break;
 case RT_RUNTIME_ARR_COMPLETE:result=ebpfos_arrival_complete_bound(&data->inventory,&data->slots[request->index],RT_ARRIVAL_BASE(request->index),request->expected);break;
#endif
#ifdef RT_OWNER_MIGRATION
 case RT_RUNTIME_MIG_BEGIN:
#ifdef RT_BINPRM_OBJECTS
  /* All three fixture roots use the same live type; a partial inventory
   * cannot authorize publication of their layout users. */
  if(request->from!=3){result=-22;break;}
  data->migration.preparation.selection=data->selection;data->migration.preparation.objects=3;
#else
  data->migration.preparation.selection=data->selection;data->migration.preparation.objects=1;
#endif
  result=ebpfos_program_migration_begin(&data->domain,&data->scan,&data->migration,registration);break;
 case RT_RUNTIME_MIG_COPY:
  if(reference->state!=EBPFOS_PROGRAM_MIGRATING || reference->handle!=data->migration.transaction.cursor.selected_version){result=-116;break;}
  result=ebpfos_migration_copy_claim(&data->inventory,&data->binding,&data->migration.transaction,request->expected,request->to);
  if(!result){int copied=rt_runtime_migrate_object(request->index
#ifdef RT_BINPRM_OBJECTS
   ,request->to
#endif
   );result=ebpfos_migration_copy_finish(&data->migration.transaction.cursor,request->expected,request->to,copied);}break;
 case RT_RUNTIME_MIG_ABORT:result=ebpfos_program_migration_abort(&data->domain,&data->migration,registration,request->expected,-125);break;
 case RT_RUNTIME_MIG_PUBLISH:result=ebpfos_program_migration_publish(&data->domain,&data->migration,registration,request->expected);break;
#endif
 case RT_RUNTIME_LOAD:result=ebpfos_program_reference_load(&data->owner,reference,&data->description,data->instructions,data->functions);break;
 case RT_RUNTIME_SELECT:
  ebpfos_link_begin(&data->selection,&data->required,1);
  result=ebpfos_link_consider(&data->selection,&data->contracts[request->index],reference->handle);
  if(!result)result=ebpfos_link_finish(&data->selection);
#ifdef RT_OWNER_EFFECTS
  if(!result)result=ebpfos_effect_begin(&registration->ledger,reference->handle,2);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_effect_record(&registration->ledger,&data->registry,i,reference->handle);
#endif
  break;
#ifdef RT_OWNER_EFFECTS
 case RT_RUNTIME_PUBLISH:
#ifdef RT_OWNER_MIGRATION
  /* A layout update requires generated copies; code-only publication bootstraps
   * the absent binding, before any owned object is reachable through an entry. */
  if(data->binding.code_version){result=-22;break;}
#endif
  result=ebpfos_program_publish_effects(&data->domain,&data->scan,&data->selection,registration,&data->registry);break;
#else
 case RT_RUNTIME_PUBLISH:result=ebpfos_program_reference_publish(&data->inventory,&data->binding,&data->scan,&data->selection,reference);break;
#endif
 case RT_RUNTIME_GATE:result=ebpfos_execution_close(&data->inventory,&data->binding);break;
 case RT_RUNTIME_REOPEN:result=ebpfos_execution_reopen(&data->inventory,&data->binding,request->expected);break;
 case RT_RUNTIME_SCAN:{
  long long generation=ebpfos_execution_snapshot(&data->inventory);if(generation<0){result=generation;break;}
  result=request->expected?ebpfos_drain_begin(&data->scan,request->expected,2,generation):ebpfos_drain_begin_absent(&data->scan,2,generation);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_drain_consider(&data->scan,&data->slots[i].record,generation);
  if(!result)result=ebpfos_drain_finish(&data->scan,ebpfos_execution_snapshot(&data->inventory));break;
 }
 case RT_RUNTIME_ENTER:
#ifdef RT_OWNER_EFFECTS
 {struct ebpfos_registered_entry entry={.slot=request->index,.kind=EBPFOS_TASK_SEGMENT};
  result=ebpfos_execution_begin_registered(&data->inventory,&data->slots[request->index],&data->binding,&data->registry,&entry);break;}
#else
 result=ebpfos_execution_begin_bound(&data->inventory,&data->slots[request->index],&data->binding,EBPFOS_TASK_SEGMENT);break;
#endif
 case RT_RUNTIME_CHANGE:result=ebpfos_execution_change(&data->inventory,&data->slots[request->index],request->expected,request->from,request->to);break;
#ifdef RT_OWNER_EFFECTS
 case RT_RUNTIME_RELEASE:result=ebpfos_program_release_effects(&data->domain,&data->scan,registration,&data->registry,request->expected);break;
 case RT_RUNTIME_REMOVE:result=ebpfos_program_remove_effects(&data->domain,&data->scan,registration,&data->registry,request->expected);break;
#else
 case RT_RUNTIME_RELEASE:result=ebpfos_program_reference_release(&data->inventory,&data->binding,&data->scan,reference,request->expected);break;
 case RT_RUNTIME_REMOVE:result=ebpfos_program_reference_remove(&data->inventory,&data->binding,&data->scan,reference,request->expected);break;
#endif
 }
#ifdef RT_LEGACY_OWNER_REPLY
 /* Diagnostic copy of the previous shared-reply transport. */
 data->result=result;
#else
 request->response=result;
#endif
#ifdef RT_OWNER_REPLY_TEST
 reply_hold(request);
#endif
#ifdef RT_OWNER_HANDOVER
 request->after=RT_OWNER_VARIANT;
#endif
 return 0;
}
char rt_runtime_license[] __attribute__((section("license"),used))="GPL";
