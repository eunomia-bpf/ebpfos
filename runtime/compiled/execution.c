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
static long long begin_locked(struct ebpfos_execution_slot *slot, ebpfos_u64 version,
                                unsigned int kind)
{
 if (slot->record.holders) return -EBUSY;
 if (slot->incarnation >= (~0ULL >> 1)) return -EOVERFLOW;
 ++slot->incarnation;
 slot->record.kind = kind;
 slot->record.code_version = version;
 slot->record.holders = EBPFOS_PENDING_ENTRY;
 return (long long)slot->incarnation;
}
long long ebpfos_execution_begin(struct ebpfos_execution_inventory *inventory,
                                  struct ebpfos_execution_slot *slot, ebpfos_u64 version,
                                  unsigned int kind)
{
 ebpfos_u64 generation;
 if (!version || kind < EBPFOS_CPU_SEGMENT || kind > EBPFOS_DEVICE_SEGMENT) return -EINVAL;
 int error = claim(inventory, &generation);
 if (error) return error;
 long long result = begin_locked(slot, version, kind);
 release(inventory, generation);
 return result;
}
long long ebpfos_execution_begin_bound(struct ebpfos_execution_inventory *inventory,
                                      struct ebpfos_execution_slot *slot,
                                      struct ebpfos_entry_binding *binding, unsigned int kind)
{
 if (kind < EBPFOS_CPU_SEGMENT || kind > EBPFOS_DEVICE_SEGMENT) return -EINVAL;
 /* Parked arrivals do not continually invalidate a drain snapshot. Recheck
  * after claiming to cover closure racing this optimistic read. */
 if (__sync_val_compare_and_swap(&binding->closed, 0, 0)) return -EAGAIN;
 ebpfos_u64 generation;
 int error = claim(inventory, &generation);
 if (error) return error;
 long long result;
 if (__sync_val_compare_and_swap(&binding->closed, 0, 0)) result = -EAGAIN;
 else if (!binding->code_version) result = -EINVAL;
 else result = begin_locked(slot, binding->code_version, kind);
 release(inventory, generation);
 return result;
}
int ebpfos_execution_close(struct ebpfos_execution_inventory *inventory,
                             struct ebpfos_entry_binding *binding)
{
 ebpfos_u64 generation;
 int error = claim(inventory, &generation);
 if (error) return error;
 if (!binding->code_version) error = -EINVAL;
 else if (__sync_val_compare_and_swap(&binding->closed, 0, 1)) error = -EALREADY;
 release(inventory, generation);
 return error;
}
int ebpfos_execution_reopen(struct ebpfos_execution_inventory *inventory,
                              struct ebpfos_entry_binding *binding, ebpfos_u64 expected_version)
{
 ebpfos_u64 generation;
 int error = claim(inventory, &generation);
 if (error) return error;
 if (!expected_version || binding->code_version != expected_version) error = -ESTALE;
 else if (__sync_val_compare_and_swap(&binding->closed, 1, 0) != 1) error = -EALREADY;
 release(inventory, generation);
 return error;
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
int ebpfos_execution_publish(struct ebpfos_execution_inventory *inventory,
                               struct ebpfos_entry_binding *binding,
                               const struct ebpfos_drain_scan *drain,
                               const struct ebpfos_link_scan *selection)
{
 ebpfos_u64 generation;
 int error = claim(inventory, &generation);
 if (error) return error;
 if (!__sync_val_compare_and_swap(&binding->closed, 0, 0)) error = -EBUSY;
 else if (selection->error) error = selection->error;
 else if (!selection->finished || selection->remaining || selection->matches != 1 || !selection->selected)
  error = -EINVAL;
 else if (drain->error) error = drain->error;
 else if (!drain->finished || drain->remaining) error = -EAGAIN;
 else if (drain->blockers) error = -EBUSY;
 else if (drain->inventory_generation != generation || drain->retiring_version != binding->code_version)
  error = -ESTALE;
 else if (selection->selected == binding->code_version) error = -EALREADY;
 else {
  binding->code_version = selection->selected;
  __sync_val_compare_and_swap(&binding->closed, 1, 0);
 }
 release(inventory, generation);
 return error;
}
