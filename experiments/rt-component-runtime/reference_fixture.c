/* SPDX-License-Identifier: GPL-2.0-only */
#include "reference_fixture.h"
#ifdef RT_REFERENCE_EFFECTS
#include "../../runtime/link/compiled/execution_writer.h"
#endif
#define SEC(s) __attribute__((section(s),used))
#ifdef RT_VM_MANAGER_HANDOVER
#include "entry_set_runtime.h"
#ifndef RT_RUNTIME_VARIANT
#define RT_RUNTIME_VARIANT 1
#endif
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_RUNTIME_VARIANT==2
extern struct rt_reference_data rt_reference_data;
extern volatile struct rt_runtime_hold rt_runtime_hold;
#else
struct rt_reference_data rt_reference_data;
volatile struct rt_runtime_hold rt_runtime_hold SEC(".data.runtime.hold")={0};
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define runtime_loop rt_reference_native_loop
#else
static long (*runtime_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
static long runtime_wait(unsigned int ordinal,void *unused)
{
 (void)unused;__sync_val_compare_and_swap(&rt_runtime_hold.entered,0,1);
 if(__sync_val_compare_and_swap(&rt_runtime_hold.stop,0,0))return 1;
 for(unsigned i=0;i<128;++i)__sync_val_compare_and_swap(&rt_runtime_hold.stop,0,0);
 rt_runtime_hold.turns=ordinal+1;return 0;
}
#else
struct rt_reference_data rt_reference_data;
#endif
#if defined(RT_REFERENCE_LAYOUT) && !defined(EBPFOS_LOAD_NATIVE_ORACLE)
struct pcpu_block_md rt_reference_owned SEC(".data.layout.old")={0};
struct pcpu_block_md_v2 rt_reference_owned_v2 SEC(".data.layout.new")={0};
#endif
#ifdef RT_PROGRAM_RETENTION
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define retention_loop rt_reference_native_loop
#else
static long (*retention_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
volatile struct rt_program_hold rt_program_hold SEC(".data.mig.result")={0};
static long retention_wait(unsigned int ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned int i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_program_hold.stop,0,0))return 1;
 return 0;
}
void ebpfos_test_migration_retention_hold(ebpfos_u64 token)
{
 if(__sync_val_compare_and_swap(&rt_program_hold.armed,token,0)!=token)return;
 __sync_val_compare_and_swap(&rt_program_hold.entered,0,1);
 retention_loop(8388608,retention_wait,(void *)0,0);
 if(!__sync_val_compare_and_swap(&rt_program_hold.stop,0,0))rt_program_hold.timed_out=1;
}
#endif
#ifdef EBPFOS_TEST_REGISTERED_ENTRY_HOLD
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define registered_loop rt_reference_native_loop
#else
static long (*registered_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
volatile struct rt_program_hold rt_registered_hold SEC(".data.registered.hold")={0};
static long registered_wait(unsigned int ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned int i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_registered_hold.stop,0,0))return 1;
 return 0;
}
void ebpfos_test_registered_entry_hold(void)
{
 if(__sync_val_compare_and_swap(&rt_registered_hold.armed,1,0)!=1)return;
 __sync_val_compare_and_swap(&rt_registered_hold.entered,0,1);
 registered_loop(8388608,registered_wait,(void *)0,0);
 if(!__sync_val_compare_and_swap(&rt_registered_hold.stop,0,0))rt_registered_hold.timed_out=1;
}
#endif
SEC("syscall") int rt_reference_manager(struct rt_reference_request *request)
{
 if(request->index>=2)return -22;
 unsigned index=request->index;
 struct rt_reference_data *data=&rt_reference_data;
 long long result;
#ifdef RT_VM_MANAGER_HANDOVER
 request->runtime_before=RT_RUNTIME_VARIANT;
#endif
 switch(request->operation){
 case RT_REF_LOAD:
  if(data->load.description.instructions>1024 || data->load.description.functions>32)return -22;
  result=ebpfos_program_reference_load(&data->owner,rt_reference_program(data,index),&data->load.description,data->load.instructions,data->load.functions);break;
 case RT_REF_INITIALIZE:
#ifdef RT_REFERENCE_EFFECTS
  if(data->domain.binding.code_version || data->owner.next_handle!=1)return -22;
  data->domain.binding.closed=1;
  result=ebpfos_drain_begin_absent(&data->scan,2,0);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_drain_consider(&data->scan,&data->slots[i].record,0);
  if(!result)result=ebpfos_drain_finish(&data->scan,0);
  ebpfos_link_begin(&data->selection,&data->contract,1);
  if(!result)result=ebpfos_link_consider(&data->selection,&data->contract,rt_reference_program(data,index)->handle);
  if(!result)result=ebpfos_link_finish(&data->selection);
  if(!result)result=ebpfos_effect_begin(&data->registrations[index].ledger,rt_reference_program(data,index)->handle,2);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_effect_record(&data->registrations[index].ledger,rt_reference_registry(data),i,rt_reference_program(data,index)->handle);
  if(!result)result=ebpfos_program_publish_effects(&data->domain,&data->scan,&data->selection,&data->registrations[index],rt_reference_registry(data));
#else
  if(rt_reference_binding(data)->code_version || rt_reference_program(data,index)->state!=EBPFOS_PROGRAM_PREPARED)return -22;
  /* Fixture bootstrap only. Later publication uses the complete cold scan. */
  rt_reference_binding(data)->code_version=rt_reference_program(data,index)->handle;
  rt_reference_program(data,index)->state=EBPFOS_PROGRAM_PUBLISHED;result=0;break;
#endif
  break;
 case RT_REF_SELECT:
  ebpfos_link_begin(&data->selection,&data->contract,1);
  result=ebpfos_link_consider(&data->selection,&data->contract,rt_reference_program(data,index)->handle);
  if(!result)result=ebpfos_link_finish(&data->selection);break;
 case RT_REF_CLOSE:result=ebpfos_execution_close(rt_reference_inventory(data),rt_reference_binding(data));break;
 case RT_REF_REOPEN:result=ebpfos_execution_reopen(rt_reference_inventory(data),rt_reference_binding(data),request->expected);break;
 case RT_REF_SCAN:{
  long long generation=ebpfos_execution_snapshot(rt_reference_inventory(data));
  if(generation<0){result=generation;break;}
  result=ebpfos_drain_begin(&data->scan,request->expected,2,generation);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_drain_consider(&data->scan,&data->slots[i].record,generation);
  if(!result)result=ebpfos_drain_finish(&data->scan,ebpfos_execution_snapshot(rt_reference_inventory(data)));break;
 }
#ifdef RT_REFERENCE_STORAGE
 case RT_REF_STORAGE_ACQUIRE:result=ebpfos_storage_acquire(&data->storage_owner,&data->storage,request->from);break;
 case RT_REF_STORAGE_RELEASE:result=ebpfos_storage_release(&data->storage,request->expected);break;
#if defined(RT_REFERENCE_DATA_ARRIVALS) || defined(RT_REGISTERED_STORAGE)
#ifdef RT_STORAGE_ROTATION
 case RT_REF_STORAGE_ROTATE:result=ebpfos_storage_rotate(rt_reference_inventory(data),&data->storage_owner,&data->storage,&data->storage_replacement,request->expected);break;
 /* Deliberate syscall/capacity failures on private copies. The actual current
  * owner/reference stays intact; a newly acquired spare remains visible. */
 case RT_REF_ROTATE_MISSING:case RT_REF_ROTATE_CAPACITY:case RT_REF_ROTATE_CLOSE_FAILURE:{
  struct ebpfos_storage_reference old=data->storage;
  struct ebpfos_storage_owner owner=data->storage_owner;
  if(request->operation==RT_REF_ROTATE_MISSING)old.map_id=~0U;
  if(request->operation==RT_REF_ROTATE_CLOSE_FAILURE)old.fd=~0U;
  if(request->operation==RT_REF_ROTATE_CAPACITY)owner.next_handle=~0ULL;
  result=ebpfos_storage_rotate(rt_reference_inventory(data),
   request->operation==RT_REF_ROTATE_CAPACITY?&owner:&data->storage_owner,&old,&data->storage_replacement,request->expected);break;
 }
 case RT_REF_ROTATE_DISCARD:result=ebpfos_storage_release(&data->storage_replacement,request->expected);break;
#endif
 case RT_REF_DATA_SCAN:{
  long long generation=ebpfos_execution_snapshot(rt_reference_inventory(data));
  if(generation<0){result=generation;break;}
  result=ebpfos_storage_scan_begin(&data->data_scan,data->storage.handle,generation,2,2);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_storage_scan_execution(&data->data_scan,&data->slots[i].record,generation);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_storage_scan_arrival(&data->data_scan,&data->arrivals[i],generation);
  if(!result)result=ebpfos_storage_scan_finish(&data->data_scan,ebpfos_execution_snapshot(rt_reference_inventory(data)));break;
 }
 case RT_REF_DATA_REMOVE:result=ebpfos_storage_remove(rt_reference_inventory(data),rt_reference_binding(data),&data->data_scan,&data->storage,request->expected);break;
#endif
 case RT_REF_SCAN_ABSENT:{
  long long generation=ebpfos_execution_snapshot(rt_reference_inventory(data));
  if(generation<0){result=generation;break;}
  result=ebpfos_drain_begin_absent(&data->scan,2,generation);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_drain_consider(&data->scan,&data->slots[i].record,generation);
  if(!result)result=ebpfos_drain_finish(&data->scan,ebpfos_execution_snapshot(rt_reference_inventory(data)));break;
 }
 case RT_REF_ACTIVATE:result=ebpfos_program_publish_effects(&data->domain,&data->scan,&data->selection,&data->registrations[index],rt_reference_registry(data));break;
#endif
#ifdef RT_REFERENCE_EFFECTS
#ifdef RT_REFERENCE_LAYOUT
 case RT_REF_PUBLISH:
  data->migration.preparation.selection=data->selection;data->migration.preparation.objects=1;
  result=ebpfos_program_migration_begin(&data->domain,&data->scan,&data->migration,&data->registrations[index]);break;
 case RT_REF_MIG_COPY:
  if(data->migration.transaction.cursor.selected_version!=rt_reference_program(data,index)->handle || rt_reference_program(data,index)->state!=EBPFOS_PROGRAM_MIGRATING){result=-116;break;}
  result=ebpfos_migration_copy_claim(&data->domain.inventory,&data->domain.binding,&data->migration.transaction,request->expected,0);
  if(result)break;
  result=index?rt_migrate_forward(&rt_reference_owned,&rt_reference_owned_v2):rt_migrate_reverse(&rt_reference_owned_v2,&rt_reference_owned);
  result=ebpfos_migration_copy_finish(&data->migration.transaction.cursor,request->expected,0,result);break;
 case RT_REF_MIG_ABORT:result=ebpfos_program_migration_abort(&data->domain,&data->migration,&data->registrations[index],request->expected,-(int)(request->from?request->from:5));break;
 case RT_REF_MIG_PUBLISH:result=ebpfos_program_migration_publish(&data->domain,&data->migration,&data->registrations[index],request->expected);break;
 case RT_REF_MIG_PREFIX:rt_reference_owned_v2.reserved^=1;result=0;break;
#else
 case RT_REF_PUBLISH:result=ebpfos_program_publish_effects(&data->domain,&data->scan,&data->selection,&data->registrations[index],rt_reference_registry(data));break;
#endif
 case RT_REF_RELEASE:result=ebpfos_program_release_effects(&data->domain,&data->scan,&data->registrations[index],rt_reference_registry(data),request->expected);break;
 case RT_REF_REMOVE:result=ebpfos_program_remove_effects(&data->domain,&data->scan,&data->registrations[index],rt_reference_registry(data),request->expected);break;
 case RT_REF_LEDGER_PREPARE:
  result=ebpfos_effect_begin(&data->registrations[index].ledger,rt_reference_program(data,index)->handle,2);
  for(unsigned i=0;i<2 && !result;++i)result=ebpfos_effect_record(&data->registrations[index].ledger,rt_reference_registry(data),i,rt_reference_program(data,index)->handle);break;
 case RT_REF_LEDGER_DAMAGE:
  data->registrations[index].ledger.records[1].before.target^=1;result=0;break;
 case RT_REF_LEDGER_REPAIR:
  data->registrations[index].ledger.records[1].before.target^=1;result=0;break;
 case RT_REF_REGISTRY_DAMAGE:
  rt_reference_registry(data)->cells[1].target^=1;result=0;break;
 case RT_REF_LEDGER_REMOVE:
  /* Diagnostic repeat of an old removal, under the inventory writer. */
  {ebpfos_u64 generation;result=claim(rt_reference_inventory(data),&generation);
   if(!result){result=ebpfos_effect_remove(&data->registrations[index].ledger,rt_reference_registry(data));release(rt_reference_inventory(data),generation);}break;}
#else
 case RT_REF_PUBLISH:result=ebpfos_program_reference_publish(rt_reference_inventory(data),rt_reference_binding(data),&data->scan,&data->selection,rt_reference_program(data,index));break;
 case RT_REF_RELEASE:result=ebpfos_program_reference_release(rt_reference_inventory(data),rt_reference_binding(data),&data->scan,rt_reference_program(data,index),request->expected);break;
 case RT_REF_REMOVE:result=ebpfos_program_reference_remove(rt_reference_inventory(data),rt_reference_binding(data),&data->scan,rt_reference_program(data,index),request->expected);break;
#endif
#ifdef RT_REGISTERED_ENTRY
 case RT_REF_REGISTERED_BEGIN:
#ifdef RT_REGISTERED_ARRIVALS
  request->dispatch.acceptance=request->expected;request->dispatch.selection.slot=request->from;request->dispatch.selection.kind=request->to;
  result=ebpfos_arrival_begin_registered(&data->domain,&data->slots[index],rt_reference_registry(data),&data->arrivals[index],&request->dispatch);break;
#else
  data->registered_entries[index].slot=request->from;data->registered_entries[index].kind=request->to;
  result=ebpfos_execution_begin_registered(rt_reference_inventory(data),&data->slots[index],rt_reference_binding(data),rt_reference_registry(data),&data->registered_entries[index]);break;
#endif
#endif
 case RT_REF_BEGIN:result=ebpfos_execution_begin_bound(rt_reference_inventory(data),&data->slots[index],rt_reference_binding(data),EBPFOS_TASK_SEGMENT);break;
 case RT_REF_CHANGE:result=ebpfos_execution_change(rt_reference_inventory(data),&data->slots[index],request->expected,request->from,request->to);break;
#if defined(RT_REFERENCE_ARRIVALS) || defined(RT_REGISTERED_ARRIVALS)
 case RT_REF_ARRIVAL_ACCEPT:{
  struct ebpfos_arrival_arguments arguments={request->from,request->to};
#if defined(RT_REFERENCE_DATA_ARRIVALS) || defined(RT_REGISTERED_STORAGE)
  result=ebpfos_storage_arrival_accept(rt_reference_inventory(data),&data->storage,&data->arrivals[index],request->expected,&arguments);break;
#else
  result=ebpfos_arrival_accept(rt_reference_inventory(data),&data->arrivals[index],request->expected,&arguments);break;
#endif
 }
 case RT_REF_ARRIVAL_BEGIN:{
  struct ebpfos_arrival_entry entry={request->expected,EBPFOS_TASK_SEGMENT};
  result=ebpfos_arrival_begin_bound(rt_reference_inventory(data),&data->slots[index],rt_reference_binding(data),&data->arrivals[index],&entry);break;
 }
 case RT_REF_ARRIVAL_COMPLETE:result=ebpfos_arrival_complete(rt_reference_inventory(data),&data->arrivals[index],request->expected);break;
#endif
#ifdef RT_REGISTERED_ARRIVALS
 case RT_REF_REGISTERED_COMPLETE:result=ebpfos_arrival_complete_bound(rt_reference_inventory(data),&data->slots[index],&data->arrivals[index],request->expected);break;
 case RT_REF_REGISTERED_DEFER:result=ebpfos_arrival_defer_bound(rt_reference_inventory(data),&data->slots[index],&data->arrivals[index],request->expected);break;
#endif
#ifdef RT_VM_MANAGER_HANDOVER
 case RT_REF_RUNTIME_HOLD:
  runtime_loop(8388608,runtime_wait,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_runtime_hold.stop,0,0)){rt_runtime_hold.timed_out=1;result=-110;}else result=0;break;
#endif
 default:return -22;
 }
#ifdef RT_VM_MANAGER_HANDOVER
 request->runtime_after=RT_RUNTIME_VARIANT;
#endif
#if defined(RT_PROGRAM_RETENTION) || defined(RT_REGISTERED_ENTRY)
 request->response=result;
#else
 data->result=result;
#endif
 return 0;
}
char rt_reference_license[] SEC("license")="GPL";
