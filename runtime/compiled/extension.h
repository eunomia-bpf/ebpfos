/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_EXTENSION_H
#define EBPFOS_COMPILED_EXTENSION_H
#include "program.h"
/* A retained BPF caller and its original implementation stay executable for
 * the domain's lifetime. Every entry that can reach the replaceable function
 * belongs to inventory. The owner supplies its complete, stable slot list and
 * retains the target program/BTF and candidate reference throughout a change.
 * No ordinary component call reads this structure.
 */
struct ebpfos_extension_domain {
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
 ebpfos_u64 base_version,extension_version;
 unsigned int target_fd,target_btf_id,link_fd,bound;
};
/* Before publication the owner closes admission, completes a fresh zero drain
 * and checks every symbol/prototype/layout contract. Selection names this
 * actual admitted, prepared reference. Mutation exclusion spans the kernel's
 * direct-call patch and the entry-epoch publication. On refusal the old graph
 * remains selected and admission remains closed for recovery.
 * Only compatible layouts may use restore below. A changed layout needs its
 * generated migration and every affected user in the enclosing closed epoch.
 */
int ebpfos_extension_publish(struct ebpfos_extension_domain *,
 const struct ebpfos_drain_scan *,const struct ebpfos_link_scan *,
 struct ebpfos_program_reference *);
/* Inverse of one published binding, after another complete closed drain.
 * Restores the retained original BPF implementation; completed data effects
 * are preserved. expected_version prevents an old inverse removing a newer
 * binding. Candidate code is still owned until separately released after a
 * fresh drain; link removal is not code-reference reclamation.
 */
int ebpfos_extension_restore(struct ebpfos_extension_domain *,
 const struct ebpfos_drain_scan *,struct ebpfos_program_reference *,
 ebpfos_u64 expected_version);
#endif
