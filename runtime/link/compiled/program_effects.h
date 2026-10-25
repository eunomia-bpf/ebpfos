/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_PROGRAM_EFFECTS_H
#define EBPFOS_PROGRAM_EFFECTS_H
#include "program.h"
#include "effects.h"
struct ebpfos_program_effect_domain {
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
};
struct ebpfos_program_registration {
 struct ebpfos_program_reference reference;
 struct ebpfos_effect_ledger ledger;
};
/* The serialized reference owner retains this journal with its program.
 * Registry membership/targets are complete and typed before publication;
 * queued callbacks and rearm producers require their own holder closure.
 * Publication uses the existing effect writer and rollback policy. No
 * ordinary source call inspects these records. */
int ebpfos_program_publish_effects(struct ebpfos_program_effect_domain *,const struct ebpfos_drain_scan *,
 const struct ebpfos_link_scan *,struct ebpfos_program_registration *,struct ebpfos_effect_registry *);
/* Detached retirement removes owned registrations before closing the program,
 * under the same fresh inventory writer. Superseding registrations survive.
 * Partial unpublished effects block discard until their inverse completes. */
int ebpfos_program_release_effects(struct ebpfos_program_effect_domain *,const struct ebpfos_drain_scan *,
 struct ebpfos_program_registration *,struct ebpfos_effect_registry *,ebpfos_u64 expected_handle);
/* Current removal keeps entry closed throughout inverse and close. An inverse
 * failure preserves the reference and binding. If close fails, the descriptor
 * record and closed binding remain with the journal's actual removed state;
 * retry does not apply the inverse twice. Descriptors are exclusively owned. */
int ebpfos_program_remove_effects(struct ebpfos_program_effect_domain *,const struct ebpfos_drain_scan *,
 struct ebpfos_program_registration *,struct ebpfos_effect_registry *,ebpfos_u64 expected_handle);
#endif
