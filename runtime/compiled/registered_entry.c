/* SPDX-License-Identifier: GPL-2.0-only */
#include "registered_entry.h"
#include "execution_writer.h"
#include "registered_entry_writer.h"
long long ebpfos_execution_begin_registered(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_execution_slot *execution,struct ebpfos_entry_binding *binding,
 const struct ebpfos_effect_registry *registry,struct ebpfos_registered_entry *entry)
{
 if(!inventory || !execution || !binding || !registry || !entry)return -EINVAL;
 unsigned int selected_slot=entry->slot,kind=entry->kind;
 if(selected_slot>=EBPFOS_EFFECT_CAPACITY || kind<EBPFOS_CPU_SEGMENT || kind>EBPFOS_DEVICE_SEGMENT)return -EINVAL;
#ifdef EBPFOS_TEST_REGISTERED_ENTRY_HOLD
 /* Scheduling diagnostic before acquiring any registered target. */
 ebpfos_test_registered_entry_hold();
#endif
 if(__sync_val_compare_and_swap(&binding->closed,0,0))return -EAGAIN;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 long long result;
 if(__sync_val_compare_and_swap(&binding->closed,0,0))result=-EAGAIN;
 else if(!binding->code_version)result=-ENODEV;
 else {
  struct ebpfos_effect_cell selected={0};
  result=select_registered_target(binding,registry,selected_slot,&selected);
  if(!result){
   result=reserve_execution(execution,selected.owner,kind,generation);
   if(result>0){entry->target=selected.target;entry->registration=selected.incarnation;}
  }
 }
 release(inventory,generation);return result;
}
