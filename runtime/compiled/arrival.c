/* SPDX-License-Identifier: GPL-2.0-only */
#include "arrival.h"
#include "execution_writer.h"
long long ebpfos_arrival_accept(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_arrival_record *record, ebpfos_u64 operation, const struct ebpfos_arrival_arguments *arguments)
{
 if(!inventory || !record || !arguments || !operation)return -EINVAL;
 ebpfos_u64 first=arguments->first,second=arguments->second,generation;
 int error=claim(inventory,&generation);if(error)return error;
 long long result;
 if(record->state==EBPFOS_ARRIVAL_WAITING || record->state==EBPFOS_ARRIVAL_CLAIMED)result=-EBUSY;
 else if(record->state!=EBPFOS_ARRIVAL_EMPTY && record->state!=EBPFOS_ARRIVAL_DONE)result=-EINVAL;
 else {
  record->arguments.first=first;record->arguments.second=second;
  record->operation=operation;record->acceptance=generation+1;record->claimant=0;
  record->state=EBPFOS_ARRIVAL_WAITING;result=generation+1;
 }
 release(inventory,generation);return result;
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
