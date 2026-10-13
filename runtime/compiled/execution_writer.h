/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_EXECUTION_WRITER_H
#define EBPFOS_EXECUTION_WRITER_H
#include "execution.h"
#include <linux/errno.h>
/* Private writer shared by execution records and registration publication. */
static inline int claim(struct ebpfos_execution_inventory *inventory, ebpfos_u64 *generation)
{
 ebpfos_u64 seen=__sync_val_compare_and_swap(&inventory->generation,0,0);
 if (seen&1) return -EAGAIN;
 if (seen>=(~0ULL>>1)-1) return -EOVERFLOW;
 if (__sync_val_compare_and_swap(&inventory->generation,seen,seen+1)!=seen) return -EAGAIN;
 *generation=seen; return 0;
}
static inline void release(struct ebpfos_execution_inventory *inventory, ebpfos_u64 generation)
{
 /* Publish record/registration stores before releasing mutation exclusion.
  * Source lock_test_and_set alone supplies only acquire ordering. */
 __sync_val_compare_and_swap(&inventory->generation,generation+1,generation+2);
}
/* Caller holds this inventory's writer; permission and kind were checked
 * before reservation. A failed reservation changes no execution record. */
static inline long long reserve_execution(struct ebpfos_execution_slot *slot,
 ebpfos_u64 version,unsigned int kind,ebpfos_u64 generation)
{
 if(slot->record.holders)return -EBUSY;
 if(slot->incarnation>=(~0ULL>>1))return -EOVERFLOW;
 /* Tickets name a reservation within this inventory, not a per-slot count.
  * A counter local to each slot lets another live slot accept the same ticket. */
 if(slot->incarnation>=generation+1)return -ESTALE;
 slot->incarnation=generation+1;
 slot->record.kind=kind;slot->record.code_version=version;
 slot->record.holders=EBPFOS_PENDING_ENTRY;
 return (long long)slot->incarnation;
}
static inline int drained(struct ebpfos_entry_binding *binding, const struct ebpfos_drain_scan *drain,
                   ebpfos_u64 generation)
{
 if (!__sync_val_compare_and_swap(&binding->closed,0,0)) return -EBUSY;
 if (drain->error) return drain->error;
 if (!drain->finished || drain->remaining) return -EAGAIN;
 if (drain->blockers) return -EBUSY;
 if (drain->inventory_generation!=generation || drain->retiring_version!=binding->code_version) return -ESTALE;
 return 0;
}
#endif
