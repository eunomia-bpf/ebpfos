/* SPDX-License-Identifier: GPL-2.0-only */
#include "arrival.h"
#include "execution_writer.h"
#include "arrival_writer.h"
long long ebpfos_arrival_accept(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_arrival_record *record, ebpfos_u64 operation, const struct ebpfos_arrival_arguments *arguments)
{
 if(!inventory || !record || !arguments || !operation)return -EINVAL;
 ebpfos_u64 first=arguments->first,second=arguments->second,generation;
 int error=claim(inventory,&generation);if(error)return error;
 long long result=accept_record(record,operation,first,second,generation);
 release(inventory,generation);return result;
}
int ebpfos_arrival_defer_bound(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_execution_slot *slot,struct ebpfos_arrival_record *record,ebpfos_u64 claimant)
{
 if(!inventory || !slot || !record || !claimant)return -EINVAL;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 if(record->claimant!=claimant || slot->incarnation!=claimant || record->state!=EBPFOS_ARRIVAL_CLAIMED)error=-ESTALE;
 else if(slot->record.holders!=EBPFOS_PENDING_ENTRY)error=-EBUSY;
 else if(!slot->record.code_version || slot->record.kind<EBPFOS_CPU_SEGMENT || slot->record.kind>EBPFOS_DEVICE_SEGMENT)error=-EINVAL;
 else{
  record->claimant=0;record->state=EBPFOS_ARRIVAL_WAITING;
  slot->record.holders=0;slot->record.code_version=0;
 }
 release(inventory,generation);return error;
}
int ebpfos_arrival_complete_bound(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_execution_slot *slot,struct ebpfos_arrival_record *record,ebpfos_u64 claimant)
{
 if(!inventory || !slot || !record || !claimant)return -EINVAL;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 if(record->claimant!=claimant || slot->incarnation!=claimant)error=-ESTALE;
 else if(record->state==EBPFOS_ARRIVAL_DONE)
  error=(!slot->record.holders && !slot->record.code_version)?-EALREADY:-ESTALE;
 else if(record->state!=EBPFOS_ARRIVAL_CLAIMED)error=-ESTALE;
 else if(slot->record.holders!=EBPFOS_EXECUTING)error=-EBUSY;
 else if(!slot->record.code_version || slot->record.kind<EBPFOS_CPU_SEGMENT || slot->record.kind>EBPFOS_DEVICE_SEGMENT)error=-EINVAL;
 else{
  record->state=EBPFOS_ARRIVAL_DONE;slot->record.holders=0;slot->record.code_version=0;
 }
 release(inventory,generation);return error;
}
long long ebpfos_arrival_claim(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_arrival_record *record, ebpfos_u64 acceptance)
{
 if(!inventory || !record || !acceptance)return -EINVAL;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 long long result;
 if(record->acceptance!=acceptance)result=-ESTALE;
 else if(record->state==EBPFOS_ARRIVAL_CLAIMED)result=-EBUSY;
 else if(record->state==EBPFOS_ARRIVAL_DONE)result=-EALREADY;
 else if(record->state!=EBPFOS_ARRIVAL_WAITING)result=-EINVAL;
 else {record->claimant=generation+1;record->state=EBPFOS_ARRIVAL_CLAIMED;result=generation+1;}
 release(inventory,generation);return result;
}
int ebpfos_arrival_complete(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_arrival_record *record, ebpfos_u64 claimant)
{
 if(!inventory || !record || !claimant)return -EINVAL;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 if(record->claimant!=claimant)error=-ESTALE;
 else if(record->state==EBPFOS_ARRIVAL_DONE)error=-EALREADY;
 else if(record->state!=EBPFOS_ARRIVAL_CLAIMED)error=-ESTALE;
 else record->state=EBPFOS_ARRIVAL_DONE;
 release(inventory,generation);return error;
}
long long ebpfos_arrival_begin_bound(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_execution_slot *slot,struct ebpfos_entry_binding *binding,
 struct ebpfos_arrival_record *record,const struct ebpfos_arrival_entry *entry)
{
 if(!inventory || !slot || !binding || !record || !entry)return -EINVAL;
 ebpfos_u64 acceptance=entry->acceptance;unsigned int kind=entry->kind;
 if(!acceptance || kind<EBPFOS_CPU_SEGMENT || kind>EBPFOS_DEVICE_SEGMENT)return -EINVAL;
 if(__sync_val_compare_and_swap(&binding->closed,0,0))return -EAGAIN;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 long long result;
 if(__sync_val_compare_and_swap(&binding->closed,0,0))result=-EAGAIN;
 else if(!binding->code_version)result=-EINVAL;
 else if(record->acceptance!=acceptance)result=-ESTALE;
 else if(record->state==EBPFOS_ARRIVAL_CLAIMED)result=-EBUSY;
 else if(record->state==EBPFOS_ARRIVAL_DONE)result=-EALREADY;
 else if(record->state!=EBPFOS_ARRIVAL_WAITING)result=-EINVAL;
 else {
  result=reserve_execution(slot,binding->code_version,kind,generation);
  if(result>0){record->claimant=generation+1;record->state=EBPFOS_ARRIVAL_CLAIMED;result=generation+1;}
 }
 release(inventory,generation);return result;
}
