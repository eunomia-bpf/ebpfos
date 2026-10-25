/* SPDX-License-Identifier: GPL-2.0-only */
#include "entry_set_fixture.h"
#include <linux/errno.h>
#ifdef RT_REFERENCE_PERCPU
#include "pcpu_percpu_storage.h"
#endif
#ifdef RT_SET_EFFECTS
#include "../../runtime/link/compiled/execution_writer.h"
#endif
#ifdef RT_REFERENCE_HANDOVER
#include "entry_set_runtime.h"
#ifndef RT_RUNTIME_VARIANT
#define RT_RUNTIME_VARIANT 1
#endif
#endif
#if defined(RT_REFERENCE_HANDOVER) && defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_RUNTIME_VARIANT==2
extern struct rt_entry_set_data rt_entry_set_data;
extern struct pcpu_block_md rt_reference_owned;
extern struct pcpu_block_md_v2 rt_reference_owned_v2;
extern volatile struct rt_runtime_hold rt_runtime_hold;
#ifdef EBPFOS_TEST_MIGRATION_ABORT_HOLD
extern volatile struct rt_abort_hold rt_abort_hold;
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
extern volatile struct rt_abort_hold rt_retention_hold;
#endif
#endif
#else
struct rt_entry_set_data rt_entry_set_data;
#ifdef EBPFOS_TEST_MIGRATION_ABORT_HOLD
volatile struct rt_abort_hold rt_abort_hold __attribute__((section(".data.mig.hold")))={0};
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
volatile struct rt_abort_hold rt_retention_hold __attribute__((section(".data.mig.result")))={0};
#endif
#endif
#ifdef RT_REFERENCE_PERCPU
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
struct pcpu_block_md rt_pcpu_old[RT_PCPU_CPUS];
struct pcpu_block_md_v2 rt_pcpu_new[RT_PCPU_CPUS];
#else
struct rt_pcpu_old_map rt_pcpu_old __attribute__((section(".maps"),used));
struct rt_pcpu_new_map rt_pcpu_new __attribute__((section(".maps"),used));
#endif
#elif defined(RT_REFERENCE_LAYOUT)
struct pcpu_block_md rt_reference_owned __attribute__((section(".data.layout.old")))={.first_free=128,.nr_bits=128};
struct pcpu_block_md_v2 rt_reference_owned_v2 __attribute__((section(".data.layout.new")))={0};
#endif
#ifdef RT_REFERENCE_HANDOVER
volatile struct rt_runtime_hold rt_runtime_hold __attribute__((section(".data.runtime.hold")))={0};
#endif
#endif
#ifdef RT_REFERENCE_HANDOVER
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define runtime_loop rt_reference_native_loop
#else
static long (*runtime_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long runtime_released(unsigned ordinal,void *unused)
{
 (void)unused;__sync_val_compare_and_swap(&rt_runtime_hold.entered,0,1);
 if(__sync_val_compare_and_swap(&rt_runtime_hold.stop,0,0))return 1;
 for(unsigned i=0;i<128;++i)__sync_val_compare_and_swap(&rt_runtime_hold.stop,0,0);
 rt_runtime_hold.turns=ordinal+1;return 0;
}
#endif
#if defined(EBPFOS_TEST_MIGRATION_ABORT_HOLD) && !(defined(RT_REFERENCE_HANDOVER) && defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_RUNTIME_VARIANT==2)
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define abort_loop rt_reference_native_loop
#else
static long (*abort_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long abort_released(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 if(__sync_val_compare_and_swap(&rt_abort_hold.stop,0,0))return 1;
 for(unsigned i=0;i<128;++i)__sync_val_compare_and_swap(&rt_abort_hold.stop,0,0);
 return 0;
}
void ebpfos_test_migration_abort_hold(ebpfos_u64 token)
{
 if(__sync_val_compare_and_swap(&rt_abort_hold.armed,0,0)!=token ||
    __sync_val_compare_and_swap(&rt_abort_hold.entered,0,1))return;
 abort_loop(8388608,abort_released,(void *)0,0);
 if(!__sync_val_compare_and_swap(&rt_abort_hold.stop,0,0))__sync_lock_test_and_set(&rt_abort_hold.timed_out,1);
}
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
static long retention_released(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 if(__sync_val_compare_and_swap(&rt_retention_hold.stop,0,0))return 1;
 for(unsigned i=0;i<128;++i)__sync_val_compare_and_swap(&rt_retention_hold.stop,0,0);
 return 0;
}
void ebpfos_test_migration_retention_hold(ebpfos_u64 token)
{
 if(__sync_val_compare_and_swap(&rt_retention_hold.armed,0,0)!=token ||
    __sync_val_compare_and_swap(&rt_retention_hold.entered,0,1))return;
 abort_loop(8388608,retention_released,(void *)0,0);
 if(!__sync_val_compare_and_swap(&rt_retention_hold.stop,0,0))__sync_lock_test_and_set(&rt_retention_hold.timed_out,1);
}
#endif
#endif
__attribute__((section("syscall"),used)) int rt_entry_set_manager(RT_SET_REQUEST_QUALIFIER struct rt_entry_set_request *request)
{
 if(!request || request->index>=RT_SET_ACTORS)return -EINVAL;
 if(request->index>1 && request->operation!=RT_SET_ENTER && request->operation!=RT_SET_CHANGE &&
    request->operation!=RT_SET_ARRIVAL_ACCEPT && request->operation!=RT_SET_ARRIVAL_BEGIN &&
    request->operation!=RT_SET_ARRIVAL_COMPLETE && request->operation!=RT_SET_COMPLETION_PAIR &&
    request->operation!=RT_SET_ARRIVAL_DEFER)return -EINVAL;
 struct rt_entry_set_data *data=&rt_entry_set_data;
 struct ebpfos_entry_set *set=request->active?rt_set_active(data):rt_set_candidate(data);
#ifdef RT_SET_EFFECTS
 struct ebpfos_entry_set_registration *registration=request->active?&data->active_registration:&data->candidate_registration;
#endif
 unsigned member_index=request->index<2?request->index:0;
 struct ebpfos_entry_set_member *member=request->active?&data->active_members[member_index]:&data->members[member_index];
#ifdef RT_REFERENCE_HANDOVER
 data->runtime_before=RT_RUNTIME_VARIANT;
#endif
 long long result=-EINVAL;
 switch(request->operation){
 case RT_SET_BEGIN:result=ebpfos_entry_set_begin(&data->loader,2);break;
 case RT_SET_LOAD:result=ebpfos_entry_set_load(&data->loader,member,&data->description,data->instructions,data->functions);break;
 case RT_SET_FINISH:
  result=ebpfos_entry_set_finish(set,request->expected);
#ifdef RT_SET_EFFECTS
  if(!result){data->candidate_registration.set=*set;data->loader.set=(struct ebpfos_entry_set){0};}
#endif
  break;
 case RT_SET_SELECT:
  ebpfos_link_begin(&data->selection,&data->contract,1);
  result=ebpfos_link_consider(&data->selection,&data->contract,set->handle);
  if(!result)result=ebpfos_link_finish(&data->selection);break;
 case RT_SET_PUBLISH:
#ifdef RT_SET_EFFECTS
  if(set==&data->loader.set){result=set->error?set->error:-EAGAIN;break;}
  result=ebpfos_entry_set_publish_effects(&data->domain,&data->scan,&data->selection,registration,rt_set_registry(data));break;
#else
  result=ebpfos_entry_set_publish(set,rt_set_inventory(data),rt_set_binding(data),&data->scan,&data->selection);break;
#endif
 case RT_SET_SAVE:
  if(rt_set_active(data)->state || rt_set_candidate(data)->state!=EBPFOS_SET_PUBLISHED){result=-EBUSY;break;}
#ifdef RT_SET_EFFECTS
  data->active_registration=data->candidate_registration;data->candidate_registration=(struct ebpfos_entry_set_registration){0};
#else
  data->active=data->loader.set;
#endif
  data->active_members[0]=data->members[0];data->active_members[1]=data->members[1];
  data->loader.set=(struct ebpfos_entry_set){0};data->members[0]=(struct ebpfos_entry_set_member){0};data->members[1]=(struct ebpfos_entry_set_member){0};result=0;break;
 case RT_SET_CLOSE:
#ifdef RT_SET_EFFECTS
  if(!request->from && set!=&data->loader.set){result=ebpfos_entry_set_close_effects(registration,member,request->expected);break;}
#endif
  result=ebpfos_entry_set_close(set,member,request->expected);break;
 case RT_SET_CLEAR:
#ifdef RT_SET_EFFECTS
  if(!request->from && set!=&data->loader.set){result=ebpfos_entry_set_clear_effects(registration,request->expected);break;}
#endif
  result=ebpfos_entry_set_clear(set,request->expected);break;
 case RT_SET_GATE:result=ebpfos_execution_close(rt_set_inventory(data),rt_set_binding(data));break;
 case RT_SET_REOPEN:result=ebpfos_execution_reopen(rt_set_inventory(data),rt_set_binding(data),request->expected);break;
 case RT_SET_SCAN:{
  long long generation=ebpfos_execution_snapshot(rt_set_inventory(data));if(generation<0){result=generation;break;}
  result=request->expected?ebpfos_drain_begin(&data->scan,request->expected,RT_SET_ACTORS,generation):ebpfos_drain_begin_absent(&data->scan,RT_SET_ACTORS,generation);
  for(unsigned i=0;i<RT_SET_ACTORS && !result;++i)result=ebpfos_drain_consider(&data->scan,&data->slots[i].record,generation);
  if(!result)result=ebpfos_drain_finish(&data->scan,ebpfos_execution_snapshot(rt_set_inventory(data)));break;
 }
 case RT_SET_RETIRE:
#ifdef RT_SET_EFFECTS
  result=ebpfos_entry_set_retire_effects(&data->domain,&data->scan,registration,rt_set_registry(data),request->expected);break;
 case RT_SET_LEDGER_PREPARE:
  result=ebpfos_effect_begin(&registration->ledger,set->handle,2);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_effect_record(&registration->ledger,rt_set_registry(data),i,
   request->active?data->active_members[i].program.handle:data->members[i].program.handle);break;
 case RT_SET_LEDGER_DAMAGE:registration->ledger.records[1].before.target^=1;result=0;break;
 case RT_SET_REGISTRY_DAMAGE:rt_set_registry(data)->cells[1].target^=1;result=0;break;
 case RT_SET_LEDGER_REPEAT:{
  ebpfos_u64 generation;result=claim(rt_set_inventory(data),&generation);
  if(!result){result=ebpfos_effect_remove(&registration->ledger,rt_set_registry(data));release(rt_set_inventory(data),generation);}break;
 }
 case RT_SET_RETIRE_RAW:
  /* Diagnostic violation of the no-registration precondition. Capture stale
   * targets after closing; never invoke them or reopen this absent binding. */
  result=ebpfos_entry_set_retire(set,rt_set_inventory(data),rt_set_binding(data),&data->scan,request->expected);break;
#ifdef RT_REFERENCE_LAYOUT
 case RT_SET_MIG_BEGIN:
  data->migration.preparation.selection=data->selection;data->migration.preparation.objects=
#ifdef RT_REFERENCE_PERCPU
   RT_PCPU_CPUS;
#else
   1;
#endif
  result=ebpfos_entry_set_migration_begin(&data->domain,&data->scan,&data->migration,registration);break;
 case RT_SET_MIG_COPY:
#ifdef RT_UNSAFE_COPY
  if(data->migration.transaction.cursor.phase!=EBPFOS_MIGRATION_COPYING || data->migration.transaction.cursor.token!=request->expected ||
     data->migration.transaction.cursor.selected_version!=set->handle || set->state!=EBPFOS_SET_MIGRATING){result=-ESTALE;break;}
  if(request->to!=data->migration.transaction.cursor.completed){result=-EINVAL;break;}
#else
  result=ebpfos_migration_copy_claim(rt_set_inventory(data),rt_set_binding(data),&data->migration.transaction,request->expected,request->to);
  if(result)break;
  if(data->migration.transaction.cursor.selected_version!=set->handle || set->state!=EBPFOS_SET_MIGRATING){
   result=ebpfos_migration_copy_finish(&data->migration.transaction.cursor,request->expected,request->to,-ESTALE);break;}
#endif
#ifdef RT_REFERENCE_COPY_COMMAND
  /* Reuse the diagnostic command channel; never part of production stores. */
  ebpfos_test_migration_abort_hold(request->expected);
#endif
#ifdef RT_REFERENCE_PERCPU
  {struct pcpu_block_md *old=rt_pcpu_old_at(request->to);struct pcpu_block_md_v2 *new=rt_pcpu_new_at(request->to);
   result=!old || !new?-ENOENT:request->from==2?rt_migrate_forward(old,new):rt_migrate_reverse(new,old);}
#else
  result=request->from==2?rt_migrate_forward(&rt_reference_owned,&rt_reference_owned_v2):rt_migrate_reverse(&rt_reference_owned_v2,&rt_reference_owned);
#endif
#ifdef RT_UNSAFE_COPY
  if(!result)result=ebpfos_migration_advance(&data->migration.transaction.cursor,request->expected,request->to);
#else
  result=ebpfos_migration_copy_finish(&data->migration.transaction.cursor,request->expected,request->to,result);
#endif
  break;
 case RT_SET_MIG_PUBLISH:result=ebpfos_entry_set_migration_publish(&data->domain,&data->migration,registration,request->expected);break;
 case RT_SET_MIG_ABORT:result=ebpfos_entry_set_migration_abort(&data->domain,&data->migration,registration,request->expected,-(int)(request->from?request->from:5));break;
 case RT_SET_MIG_PREFIX:
#ifdef RT_REFERENCE_PERCPU
  {struct pcpu_block_md_v2 *object=rt_pcpu_new_at(request->to);if(!object){result=-ENOENT;break;}object->reserved^=1;}
#else
  rt_reference_owned_v2.reserved^=1;
#endif
  result=0;break;
#endif
#else
  result=ebpfos_entry_set_retire(set,rt_set_inventory(data),rt_set_binding(data),&data->scan,request->expected);break;
#endif
#ifdef RT_REFERENCE_ARRIVALS
 case RT_SET_ARRIVAL_ACCEPT:{
  struct ebpfos_arrival_arguments arguments={request->from,request->to};
  result=ebpfos_arrival_accept(rt_set_inventory(data),&data->arrivals[request->index],request->expected,&arguments);break;
 }
 case RT_SET_ARRIVAL_BEGIN:{
  struct ebpfos_arrival_entry entry={request->expected,EBPFOS_TASK_SEGMENT};
  result=ebpfos_arrival_begin_bound(rt_set_inventory(data),&data->slots[request->index],rt_set_binding(data),&data->arrivals[request->index],&entry);break;
 }
 case RT_SET_ARRIVAL_DEFER:
#ifdef RT_UNSAFE_DEFER
  result=ebpfos_execution_change(rt_set_inventory(data),&data->slots[request->index],request->expected,EBPFOS_PENDING_ENTRY,0);break;
#else
  result=ebpfos_arrival_defer_bound(rt_set_inventory(data),&data->slots[request->index],&data->arrivals[request->index],request->expected);break;
#endif
 case RT_SET_ARRIVAL_COMPLETE:
#ifdef RT_BOUND_COMPLETION
  result=ebpfos_arrival_complete_bound(rt_set_inventory(data),&data->slots[request->index],&data->arrivals[request->index],request->expected);break;
#else
  result=ebpfos_arrival_complete(rt_set_inventory(data),&data->arrivals[request->index],request->expected);break;
#endif
 case RT_SET_COMPLETION_PAIR:{
  unsigned completing_index=request->from;
  if(completing_index>=RT_SET_ACTORS){result=-EINVAL;break;}
  struct ebpfos_execution_slot *completing_slot=&data->slots[completing_index];
#ifdef RT_BOUND_COMPLETION
  result=ebpfos_arrival_complete_bound(rt_set_inventory(data),completing_slot,&data->arrivals[request->index],request->expected);
#else
  result=ebpfos_arrival_complete(rt_set_inventory(data),&data->arrivals[request->index],request->expected);
  if(!result)result=ebpfos_execution_change(rt_set_inventory(data),completing_slot,request->expected,EBPFOS_EXECUTING,0);
#endif
  break;
 }
#endif
#ifdef RT_REFERENCE_HANDOVER
 case RT_SET_RUNTIME_HOLD:
  runtime_loop(8388608,runtime_released,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_runtime_hold.stop,0,0)){rt_runtime_hold.timed_out=1;result=-110;}else result=0;break;
#endif
#ifdef RT_REFERENCE_PERCPU
 case RT_SET_PCPU_INITIALIZE:
  result=0;
  for(unsigned cpu=0;cpu<RT_PCPU_CPUS;++cpu){struct pcpu_block_md *old=rt_pcpu_old_at(cpu);if(!old){result=-ENOENT;break;}
   *old=(struct pcpu_block_md){.first_free=128,.nr_bits=128};}
  break;
#endif
 case RT_SET_ENTER:result=ebpfos_execution_begin_bound(rt_set_inventory(data),&data->slots[request->index],rt_set_binding(data),EBPFOS_TASK_SEGMENT);break;
 case RT_SET_CHANGE:result=ebpfos_execution_change(rt_set_inventory(data),&data->slots[request->index],request->expected,request->from,request->to);break;
 }
#ifdef RT_REFERENCE_HANDOVER
 data->runtime_after=RT_RUNTIME_VARIANT;
 unsigned phase=data->migration.transaction.cursor.phase;
 data->runtime_continuation=phase==EBPFOS_MIGRATION_COPYING || phase==EBPFOS_MIGRATION_COPY_OWNED ||
  phase==EBPFOS_MIGRATION_ABORTING || phase==EBPFOS_MIGRATION_PUBLISHING;
#endif
#ifdef RT_REFERENCE_RACING
 request->response=result;
#ifdef RT_UNSAFE_SHARED_RESPONSE
 /* Diagnostic shared mailbox: atomic stores prevent a C data race, but
  * cannot associate one reply with each completed command. */
 __sync_lock_test_and_set(&data->result,result);
#endif
#else
 data->result=result;
#endif
 return 0;
}
char rt_entry_set_license[] __attribute__((section("license"),used))="GPL";
