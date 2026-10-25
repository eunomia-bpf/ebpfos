/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_EXTENSION_LAYOUT_H
#define EBPFOS_COMPILED_EXTENSION_LAYOUT_H
#include "extension.h"
#include "migration.h"
struct ebpfos_extension_layout {
 struct ebpfos_migration_preparation preparation;
 struct ebpfos_migration_domain transaction;
 struct ebpfos_effect_ledger base_ledger;
 ebpfos_u64 token;
 unsigned int to_base,changed,new_link_fd;
};
/* The owner supplies every object and layout user, verified typed migrators,
 * immutable contracts and disjoint inactive destinations. Copies use the
 * ordinary migration copy_claim/copy_finish pair. No source object may be
 * accessed by the new graph before publication completes. */
long long ebpfos_extension_layout_begin(struct ebpfos_extension_domain *,
 const struct ebpfos_drain_scan *,struct ebpfos_extension_layout *,
 struct ebpfos_extension_registration *);
int ebpfos_extension_layout_abort(struct ebpfos_extension_domain *,
 struct ebpfos_extension_layout *,struct ebpfos_extension_registration *,
 ebpfos_u64 token,int error);
/* Direct-code patch, export metadata and type-user graph publish under the
 * writer retained by begin. A refused publication undoes the code patch and
 * journal before releasing the old graph. An unavailable inverse retains the
 * closed writer and command token; retry resumes that inverse. Abort leaves
 * admission closed so the entry owner can reopen the unchanged old graph.
 * No writes to transaction/registration follow migration_complete. */
int ebpfos_extension_layout_publish(struct ebpfos_extension_domain *,
 struct ebpfos_extension_layout *,struct ebpfos_extension_registration *,
 ebpfos_u64 token);
#endif
