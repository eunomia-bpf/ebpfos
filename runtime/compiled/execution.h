/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_EXECUTION_H
#define EBPFOS_COMPILED_EXECUTION_H
#include "drain.h"
struct ebpfos_execution_inventory { ebpfos_u64 generation; };
struct ebpfos_execution_slot {
 struct ebpfos_execution_record record;
 ebpfos_u64 incarnation;
};
/* A reservation uses the inventory writer's non-repeating positive ticket.
 * Tickets are unique across slots in that inventory; a ticket from another
 * slot cannot complete this one. Inventory and slot membership/lifetime stay
 * fixed through all retained reservations. Different inventories have separate
 * ticket spaces and may not exchange slots or reset a live inventory. */
struct ebpfos_entry_binding {
 ebpfos_u64 code_version, closed, incarnation;
};
/* Boundary operations, not ordinary component-call instrumentation. The
 * inventory and its slots have stable membership/lifetime supplied by their
 * owner. Each segment retains its returned incarnation until it leaves.
 * Interrupted/suspended segments keep their slot; reuse requires completion.
 * A failed -EAGAIN transition must be retried outside affected source code.
 * Record operations do not enumerate frames, publish code or acquire
 * executable references. Their owner must provide those. An entry protected
 * by the binding below uses begin_bound, rather than the unbound primitive.
 */
/* Unbound primitive: its caller must already hold entry permission through
 * its own boundary protocol. Returns the positive incarnation or a negative
 * errno. Returning the scalar
 * prevents an output pointer from aliasing the inventory writer state. */
long long ebpfos_execution_begin(struct ebpfos_execution_inventory *, struct ebpfos_execution_slot *,
                                  ebpfos_u64 version, unsigned int kind);
int ebpfos_execution_change(struct ebpfos_execution_inventory *, struct ebpfos_execution_slot *,
                             ebpfos_u64 incarnation, unsigned int from, unsigned int to);
/* Returns an even generation, including zero, or a negative errno. */
long long ebpfos_execution_snapshot(struct ebpfos_execution_inventory *);
/* Binding selection and pending-entry reservation are one writer operation.
 * The owner associates this binding with this inventory for its whole lifetime.
 * No affected code, object, layout or executable address may be acquired before
 * begin_bound succeeds. A closed entry returns -EAGAIN without changing a slot;
 * the entry/scheduler retains the operation outside the affected closure.
 * Existing segments may still change/complete while admission is closed.
 */
long long ebpfos_execution_begin_bound(struct ebpfos_execution_inventory *,
                                      struct ebpfos_execution_slot *,
                                      struct ebpfos_entry_binding *, unsigned int kind);
int ebpfos_execution_close(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *);
/* Abort closure only: this cannot publish a different code version. An abort
 * preserves the post-drain state; it never restores an earlier inventory. */
int ebpfos_execution_reopen(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
                             ebpfos_u64 expected_version);
/* Publish a prepared entry graph under the inventory writer, then release
 * admission in the same operation. The owner has already admitted the entire
 * graph, owns its executable references, and supplied the immutable registry
 * inspected by selection. Link metadata is compatibility, not code authority.
 * The drain must cover this binding's complete affected execution inventory;
 * its generation is checked after acquiring mutation exclusion. This operation
 * publishes an entry binding, not instruction patches or code retirement.
 */
int ebpfos_execution_publish(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
                              const struct ebpfos_drain_scan *, const struct ebpfos_link_scan *);
#endif
