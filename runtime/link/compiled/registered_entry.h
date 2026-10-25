/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_REGISTERED_ENTRY_H
#define EBPFOS_REGISTERED_ENTRY_H
#include "effects.h"
struct ebpfos_registered_entry {
 ebpfos_u64 target,registration;
 unsigned int slot,kind;
};
/* At a scheduling/entry boundary, select a registered export and reserve its
 * pending execution under the same inventory writer. No target, layout or
 * object address may be acquired before success. The registry is the complete
 * typed registry associated with this binding; its targets name admitted,
 * exclusively retained program references, not executable authority.
 * Inventory/slot/registry/entry storage is stable, disjoint and owned. Caller
 * supplies slot/kind, retains the positive reservation ticket and selected
 * metadata until actual execution return, then uses execution_change to leave.
 * Publication/removal use this same inventory; every reservation slot is part
 * of their drain. Refusal preserves slot and selection output. This does not
 * enumerate queues, preserve timer deadlines or close registration producers.
 * Ordinary source calls do not inspect this record or the registry. */
long long ebpfos_execution_begin_registered(struct ebpfos_execution_inventory *,
 struct ebpfos_execution_slot *,struct ebpfos_entry_binding *,
 const struct ebpfos_effect_registry *,struct ebpfos_registered_entry *);
#ifdef EBPFOS_TEST_REGISTERED_ENTRY_HOLD
void ebpfos_test_registered_entry_hold(void);
#endif
#endif
