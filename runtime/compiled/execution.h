/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_EXECUTION_H
#define EBPFOS_COMPILED_EXECUTION_H
#include "drain.h"
struct ebpfos_execution_inventory { ebpfos_u64 generation; };
struct ebpfos_execution_slot {
 struct ebpfos_execution_record record;
 ebpfos_u64 incarnation;
};
/* Boundary operations, not ordinary component-call instrumentation. The
 * inventory and its slots have stable membership/lifetime supplied by their
 * owner. Each segment retains its returned incarnation until it leaves.
 * Interrupted/suspended segments keep their slot; reuse requires completion.
 * A failed -EAGAIN transition must be retried outside affected source code.
 * These operations do not close entry admission, enumerate frames, publish
 * code or acquire executable references. Their owner must provide those.
 */
/* Returns the positive incarnation or a negative errno. Returning the scalar
 * prevents an output pointer from aliasing the inventory writer state. */
long long ebpfos_execution_begin(struct ebpfos_execution_inventory *, struct ebpfos_execution_slot *,
                                  ebpfos_u64 version, unsigned int kind);
int ebpfos_execution_change(struct ebpfos_execution_inventory *, struct ebpfos_execution_slot *,
                             ebpfos_u64 incarnation, unsigned int from, unsigned int to);
/* Returns an even generation, including zero, or a negative errno. */
long long ebpfos_execution_snapshot(struct ebpfos_execution_inventory *);
#endif
