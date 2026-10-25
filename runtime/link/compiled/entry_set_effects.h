/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_ENTRY_SET_EFFECTS_H
#define EBPFOS_COMPILED_ENTRY_SET_EFFECTS_H
#include "entry_set.h"
#include "program_effects.h"
struct ebpfos_entry_set_registration {
 struct ebpfos_entry_set set;
 struct ebpfos_effect_ledger ledger;
};
/* One serialized cold owner moves the complete finished set into its stable
 * registration, retaining all members and this exact journal. Each target
 * names an admitted member; the complete typed registrations and all external
 * producers are supplied by their owner. Publication uses one existing entry
 * writer and journal rollback. Source callbacks/deadlines/rearm need their own
 * representation. None of these operations runs on an ordinary source call. */
int ebpfos_entry_set_publish_effects(struct ebpfos_program_effect_domain *,const struct ebpfos_drain_scan *,
 const struct ebpfos_link_scan *,struct ebpfos_entry_set_registration *,struct ebpfos_effect_registry *);
/* A current set must be closed/drained. Detached removal checks the fresh
 * complete scan of that version and preserves superseding targets. An inverse
 * failure retains every descriptor and the closed current binding. Success
 * removes registrations before making the set closable; descriptor closes
 * can then be streamed independently without applying the inverse twice. */
int ebpfos_entry_set_retire_effects(struct ebpfos_program_effect_domain *,const struct ebpfos_drain_scan *,
 struct ebpfos_entry_set_registration *,struct ebpfos_effect_registry *,ebpfos_u64 expected_handle);
/* An unpublished partial journal blocks discard until its exact inverse has
 * finished. A published journal cannot be bypassed by descriptor close. */
int ebpfos_entry_set_close_effects(struct ebpfos_entry_set_registration *,struct ebpfos_entry_set_member *,ebpfos_u64 expected_handle);
int ebpfos_entry_set_clear_effects(struct ebpfos_entry_set_registration *,ebpfos_u64 expected_handle);
#endif
