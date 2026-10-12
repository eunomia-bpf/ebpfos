/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_EFFECTS_H
#define EBPFOS_COMPILED_EFFECTS_H
#include "execution.h"
/* Reserved registration storage. Exhaustion refuses before publication; it
 * never truncates a source registration sequence. Slots have stable identity,
 * membership and lifetime supplied by the registration owner. These scalar
 * targets name already admitted entries; they grant no executable authority.
 */
#define EBPFOS_EFFECT_CAPACITY 8
#define EBPFOS_EFFECT_IDENTITIES 1
struct ebpfos_effect_cell { ebpfos_u64 owner, target, incarnation; };
struct ebpfos_effect_registry { struct ebpfos_effect_cell cells[EBPFOS_EFFECT_CAPACITY]; };
enum ebpfos_effect_state { EBPFOS_EFFECT_EMPTY, EBPFOS_EFFECT_PREPARED,
 EBPFOS_EFFECT_PUBLISHED, EBPFOS_EFFECT_ROLLED_BACK, EBPFOS_EFFECT_REMOVED };
enum ebpfos_effect_record_state { EBPFOS_EFFECT_PENDING, EBPFOS_EFFECT_APPLIED,
 EBPFOS_EFFECT_COMMITTED, EBPFOS_EFFECT_REVERSED };
struct ebpfos_effect_record {
 struct ebpfos_effect_cell before, after;
 unsigned int slot, state;
};
struct ebpfos_effect_ledger {
 struct ebpfos_effect_record records[EBPFOS_EFFECT_CAPACITY];
 ebpfos_u64 owner, incarnation;
 unsigned int expected, recorded, applied, state;
};
/* One journal per publication of a registering version. Its owner serializes preparation and
 * supplies typed target completeness and executable references. Registry
 * mutation, including abort and removal, requires the same inventory writer
 * as entry admission and a closed, drained affected domain. No ordinary call
 * uses this ledger. A source unregister pair, deadline, queued effect or rearm
 * producer needs its own representation; scalar entry bindings are not those.
 */
int ebpfos_effect_begin(struct ebpfos_effect_ledger *, ebpfos_u64 owner, unsigned int count);
int ebpfos_effect_record(struct ebpfos_effect_ledger *, const struct ebpfos_effect_registry *,
                          unsigned int slot, ebpfos_u64 target);
/* Apply supplies the positive writer token owned by this publication. The
 * owner retains the published ledger until its matching registrations are
 * removed; republishing the same code creates distinct registration identities. */
int ebpfos_effect_apply(struct ebpfos_effect_ledger *, struct ebpfos_effect_registry *, ebpfos_u64 incarnation);
int ebpfos_effect_rollback(struct ebpfos_effect_ledger *, struct ebpfos_effect_registry *);
int ebpfos_effect_commit(struct ebpfos_effect_ledger *);
int ebpfos_effect_remove(struct ebpfos_effect_ledger *, struct ebpfos_effect_registry *);
int ebpfos_execution_publish_effects(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 const struct ebpfos_drain_scan *, const struct ebpfos_link_scan *,
 struct ebpfos_effect_ledger *, struct ebpfos_effect_registry *);
/* Removal concerns registrations only, not code/storage reclamation. Removing
 * the current version clears its entry binding and leaves admission closed.
 * Removing a superseded version never restores its former predecessor.
 */
int ebpfos_execution_remove_effects(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 const struct ebpfos_drain_scan *, struct ebpfos_effect_ledger *, struct ebpfos_effect_registry *);
#endif
