/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_ARRIVAL_WRITER_H
#define EBPFOS_ARRIVAL_WRITER_H
#include "arrival.h"
#include <linux/errno.h>
/* Private transition. The caller holds the associated inventory writer and
 * has validated the record, scalar operation and stable argument values. */
static inline long long accept_record(struct ebpfos_arrival_record *record,ebpfos_u64 operation,
 ebpfos_u64 first,ebpfos_u64 second,ebpfos_u64 generation)
{
 if(record->state==EBPFOS_ARRIVAL_WAITING || record->state==EBPFOS_ARRIVAL_CLAIMED)return -EBUSY;
 if(record->state!=EBPFOS_ARRIVAL_EMPTY && record->state!=EBPFOS_ARRIVAL_DONE)return -EINVAL;
 record->arguments.first=first;record->arguments.second=second;
 record->operation=operation;record->acceptance=generation+1;record->claimant=0;
 record->state=EBPFOS_ARRIVAL_WAITING;return generation+1;
}
#endif
