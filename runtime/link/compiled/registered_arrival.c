/* SPDX-License-Identifier: GPL-2.0-only */
#include "registered_arrival.h"
#include "registered_entry_writer.h"
#include "execution_writer.h"
long long ebpfos_arrival_begin_registered(struct ebpfos_program_effect_domain *domain,
 struct ebpfos_execution_slot *execution,const struct ebpfos_effect_registry *registry,
 struct ebpfos_arrival_record *record,struct ebpfos_registered_arrival_entry *entry)
{
 if(!domain || !execution || !registry || !record || !entry)return -EINVAL;
 ebpfos_u64 acceptance=entry->acceptance;
 unsigned int selected_slot=entry->selection.slot,kind=entry->selection.kind;
 if(!acceptance || selected_slot>=EBPFOS_EFFECT_CAPACITY || kind<EBPFOS_CPU_SEGMENT || kind>EBPFOS_DEVICE_SEGMENT)return -EINVAL;
#ifdef EBPFOS_TEST_REGISTERED_ENTRY_HOLD
 ebpfos_test_registered_entry_hold();
#endif
 if(__sync_val_compare_and_swap(&domain->binding.closed,0,0))return -EAGAIN;
 ebpfos_u64 generation;int error=claim(&domain->inventory,&generation);if(error)return error;
 long long result;
 if(__sync_val_compare_and_swap(&domain->binding.closed,0,0))result=-EAGAIN;
 else if(!domain->binding.code_version)result=-ENODEV;
 else if(record->acceptance!=acceptance)result=-ESTALE;
 else if(record->state==EBPFOS_ARRIVAL_CLAIMED)result=-EBUSY;
 else if(record->state==EBPFOS_ARRIVAL_DONE)result=-EALREADY;
 else if(record->state!=EBPFOS_ARRIVAL_WAITING)result=-EINVAL;
 else {
  struct ebpfos_effect_cell selected={0};
  result=select_registered_target(&domain->binding,registry,selected_slot,&selected);
  if(!result){
   result=reserve_execution(execution,selected.owner,kind,generation);
   if(result>0){
    record->claimant=generation+1;record->state=EBPFOS_ARRIVAL_CLAIMED;
    entry->selection.target=selected.target;entry->selection.registration=selected.incarnation;
   }
  }
 }
 release(&domain->inventory,generation);return result;
}
