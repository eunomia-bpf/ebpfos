/* SPDX-License-Identifier: GPL-2.0-only */
#include "execution.h"
#include <linux/errno.h>

/* Single non-sleeping writer attempt. Odd generations mean mutation is in
 * progress. Monotonic even generations delimit consistent inspections. */
static int claim(struct ebpfos_execution_inventory *inventory, ebpfos_u64 *generation)
{
 ebpfos_u64 seen = __sync_val_compare_and_swap(&inventory->generation, 0, 0);
 if (seen & 1) return -EAGAIN;
 if (seen >= (~0ULL >> 1)-1) return -EOVERFLOW;
 if (__sync_val_compare_and_swap(&inventory->generation, seen, seen+1) != seen)
  return -EAGAIN;
 *generation = seen;
 return 0;
}
static void release(struct ebpfos_execution_inventory *inventory, ebpfos_u64 generation)
{
 /* Publish the preceding record stores, as well as releasing the writer.
  * lock_test_and_set has only acquire ordering in the source language. */
 __sync_val_compare_and_swap(&inventory->generation, generation+1, generation+2);
}
long long ebpfos_execution_snapshot(struct ebpfos_execution_inventory *inventory)
{
 ebpfos_u64 seen = __sync_val_compare_and_swap(&inventory->generation, 0, 0);
 if (seen & 1) return -EAGAIN;
 if (seen > (~0ULL >> 1)) return -EOVERFLOW;
 return (long long)seen;
}
long long ebpfos_execution_begin(struct ebpfos_execution_inventory *inventory,
                                  struct ebpfos_execution_slot *slot, ebpfos_u64 version,
                                  unsigned int kind)
{
 ebpfos_u64 generation;
 if (!version || kind < EBPFOS_CPU_SEGMENT || kind > EBPFOS_DEVICE_SEGMENT) return -EINVAL;
 int error = claim(inventory, &generation);
 if (error) return error;
 if (slot->record.holders) error = -EBUSY;
 else if (slot->incarnation >= (~0ULL >> 1)) error = -EOVERFLOW;
 else {
  ++slot->incarnation;
  slot->record.kind = kind;
  slot->record.code_version = version;
  slot->record.holders = EBPFOS_PENDING_ENTRY;
 }
 long long result = error ? error : (long long)slot->incarnation;
 release(inventory, generation);
 return result;
}
int ebpfos_execution_change(struct ebpfos_execution_inventory *inventory,
                             struct ebpfos_execution_slot *slot, ebpfos_u64 incarnation,
                             unsigned int from, unsigned int to)
{
 if (!((from == EBPFOS_PENDING_ENTRY && (to == EBPFOS_EXECUTING || !to)) ||
       (from == EBPFOS_EXECUTING && (to == EBPFOS_SAVED_RETURN || !to)) ||
       (from == EBPFOS_SAVED_RETURN && to == EBPFOS_EXECUTING))) return -EINVAL;
 ebpfos_u64 generation;
 int error = claim(inventory, &generation);
 if (error) return error;
 if (!incarnation || slot->incarnation != incarnation) error = -ESTALE;
 else if (slot->record.holders != from) error = -EBUSY;
 else {
  slot->record.holders = to;
  if (!to) slot->record.code_version = 0;
 }
 release(inventory, generation);
 return error;
}
