/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_PROGRAM_MIGRATION_H
#define EBPFOS_PROGRAM_MIGRATION_H
#include "program_effects.h"
#include "migration.h"
struct ebpfos_program_migration {
 struct ebpfos_migration_preparation preparation;
 struct ebpfos_migration_domain transaction;
};
/* Serialized cold owner prepares selection/object count in stable storage.
 * Begin takes the journal from the actual loaded registration, reserves the
 * existing closed/drained writer and pins that reference until abort/commit.
 * All layout users/objects and disjoint inactive storage remain owner duties.
 * The transaction's exports are the domain's sole registration registry.
 * Preparation and transaction must be disjoint from registration/execution.
 */
long long ebpfos_program_migration_begin(struct ebpfos_program_effect_domain *,const struct ebpfos_drain_scan *,
 struct ebpfos_program_migration *,struct ebpfos_program_registration *);
/* Caller retains begin's token. The generated migrator accesses actual objects
 * between copy_claim and copy_finish; publication requires complete copying. Abort preserves
 * the loaded descriptor and post-drain old state. An inverse failure retains
 * both the writer and migrating reference for repair. Completed journals are
 * retained with reference state under the command and inventory writer before
 * binding publication or release. Refused commands cannot retain a result;
 * only the winning invocation completes once, with no later metadata stores.
 * Source calls inspect neither reference state nor the migration journal. */
int ebpfos_program_migration_publish(struct ebpfos_program_effect_domain *,struct ebpfos_program_migration *,
 struct ebpfos_program_registration *,ebpfos_u64 token);
int ebpfos_program_migration_abort(struct ebpfos_program_effect_domain *,struct ebpfos_program_migration *,
 struct ebpfos_program_registration *,ebpfos_u64 token,int error);
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
void ebpfos_test_migration_retention_hold(ebpfos_u64 token);
#endif
#endif
