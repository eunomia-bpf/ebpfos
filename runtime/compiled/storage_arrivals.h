/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_STORAGE_ARRIVALS_H
#define EBPFOS_STORAGE_ARRIVALS_H
#include "storage.h"
#include "arrival.h"
struct ebpfos_storage_scan {
 struct ebpfos_drain_scan executions;
 ebpfos_u64 storage_handle,remaining,pending;
 unsigned int finished;
 int error;
};
/* One object owner supplies complete, stable, nonoverlapping execution and
 * accepted-operation inventories, all associated with this storage reference.
 * Acceptance and destruction use the same writer. Raw reference acquisition/
 * rotation is serialized by that owner and must preserve an existing object
 * reference throughout rotation. This grants no pointer or layout authority. */
long long ebpfos_storage_arrival_accept(struct ebpfos_execution_inventory *,const struct ebpfos_storage_reference *,
 struct ebpfos_arrival_record *,ebpfos_u64 operation,const struct ebpfos_arrival_arguments *);
int ebpfos_storage_scan_begin(struct ebpfos_storage_scan *,ebpfos_u64 storage_handle,
 ebpfos_u64 generation,ebpfos_u64 executions,ebpfos_u64 arrivals);
int ebpfos_storage_scan_execution(struct ebpfos_storage_scan *,const struct ebpfos_execution_record *,ebpfos_u64 generation);
int ebpfos_storage_scan_arrival(struct ebpfos_storage_scan *,const struct ebpfos_arrival_record *,ebpfos_u64 generation);
int ebpfos_storage_scan_finish(struct ebpfos_storage_scan *,ebpfos_u64 generation);
/* End data lifetime only with absent/closed entries, a complete fresh zero
 * scan of every execution and accepted-operation holder, and the saved storage
 * ownership handle. Pending input keeps data alive even with no code loaded.
 * Successful close clears the reference under the writer, preventing subsequent
 * object-bound acceptance. Complete external alias/producer closure remains
 * the owner's obligation; an ID or these records cannot discover it. */
int ebpfos_storage_remove(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 const struct ebpfos_storage_scan *,struct ebpfos_storage_reference *,ebpfos_u64 expected_handle);
#endif
