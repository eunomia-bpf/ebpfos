/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_REGISTERED_ARRIVAL_H
#define EBPFOS_REGISTERED_ARRIVAL_H
#include "registered_entry.h"
#include "arrival.h"
#include "program_effects.h"
struct ebpfos_registered_arrival_entry {
 struct ebpfos_registered_entry selection;
 ebpfos_u64 acceptance;
};
/* One boundary operation claims an exact accepted scalar input, selects the
 * current typed registered target and reserves pending execution. The positive
 * return is both the input claimant and execution ticket. Failure preserves
 * input/slot/selection output; caller retains the acceptance saved at accept.
 * Entry is a private per-invocation descriptor with stable slot/kind inputs;
 * target/registration are outputs retained by that successful owner. Binding,
 * registry, input and execution have one stable associated inventory and
 * disjoint live storage. Caller supplies complete typed target references.
 * Use arrival_complete_bound after actual source return, or defer_bound only
 * before execution. Neither retries a source effect. After deferral relinquish
 * the selected metadata and obtain a fresh selection on the next dispatch.
 * A deferred scalar record may span a layout epoch only when its arguments
 * are layout-independent and it retains no old object/target reference. The
 * complete layout-user set must still drain before migration/publication.
 * Object-associated acceptance uses storage_arrival_accept and a complete
 * storage scan counting this input until client completion. Compatible code
 * may reload over the same retained object while its input waits without code.
 * If client acknowledgement outlives actual source return, its owner may end
 * the returned execution frame and retain the claimed input for arrival_complete;
 * that input still holds the object even when no execution/code remains.
 * This does not discover queues, payload aliases, layout users or producers. */
long long ebpfos_arrival_begin_registered(struct ebpfos_program_effect_domain *,
 struct ebpfos_execution_slot *,const struct ebpfos_effect_registry *,
 struct ebpfos_arrival_record *,struct ebpfos_registered_arrival_entry *);
#endif
