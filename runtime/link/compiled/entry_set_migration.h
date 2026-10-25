/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_ENTRY_SET_MIGRATION_H
#define EBPFOS_COMPILED_ENTRY_SET_MIGRATION_H
#include "entry_set_effects.h"
#include "migration.h"
struct ebpfos_entry_set_migration {
 struct ebpfos_migration_preparation preparation;
 struct ebpfos_migration_domain transaction;
};
/* The serialized cold owner prepares every admitted entry, typed link,
 * migrator and object/user inventory. Begin takes the actual registration's
 * journal under the closed/drained writer, retaining the entire ready set.
 * Its transaction exports are the domain's sole live registry. Objects and
 * disjoint inactive storage remain owner duties; no ordinary call uses this. */
long long ebpfos_entry_set_migration_begin(struct ebpfos_program_effect_domain *,const struct ebpfos_drain_scan *,
 struct ebpfos_entry_set_migration *,struct ebpfos_entry_set_registration *);
/* Generated stores run between migration_copy_claim and migration_copy_finish.
 * That claim excludes abort/publication and another copy until the last store
 * and progress update; the actual invocation separately retains its code.
 * Only complete copying can publish every
 * entry and the new layout. Saved begin token and selected set bind commands
 * to this transaction. Abort retains every descriptor and post-drain old
 * data; an unavailable inverse retains the writer and migrating set for repair.
 * Actual journals and set state are retained under the same command before
 * binding publication or writer release; refused commands cannot retain them. */
int ebpfos_entry_set_migration_publish(struct ebpfos_program_effect_domain *,struct ebpfos_entry_set_migration *,
 struct ebpfos_entry_set_registration *,ebpfos_u64 token);
int ebpfos_entry_set_migration_abort(struct ebpfos_program_effect_domain *,struct ebpfos_entry_set_migration *,
 struct ebpfos_entry_set_registration *,ebpfos_u64 token,int error);
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
void ebpfos_test_migration_retention_hold(ebpfos_u64 token);
#endif
#endif
