/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_MIGRATION_H
#define EBPFOS_COMPILED_MIGRATION_H
#include "effects.h"
enum ebpfos_migration_phase { EBPFOS_MIGRATION_IDLE, EBPFOS_MIGRATION_COPYING,
 EBPFOS_MIGRATION_ABORTED, EBPFOS_MIGRATION_PUBLISHED,
 EBPFOS_MIGRATION_ABORTING, EBPFOS_MIGRATION_PUBLISHING, EBPFOS_MIGRATION_COPY_OWNED };
struct ebpfos_migration_cursor {
 ebpfos_u64 token, retiring_version, selected_version, expected, completed;
 unsigned int phase;
 int error;
};
/* Immutable preparation supplied by the owner. Begin copies it while claiming
 * the closed, drained domain. Later preparation cannot change the transaction. */
struct ebpfos_migration_preparation {
 struct ebpfos_link_scan selection;
 struct ebpfos_effect_ledger journal;
 ebpfos_u64 objects;
};
struct ebpfos_migration_domain {
 struct ebpfos_migration_cursor cursor;
 struct ebpfos_effect_registry exports;
 struct ebpfos_effect_ledger journal;
};
/* The owner prepares admitted typed callers/migrators, complete object/user
 * inventories and disjoint inactive storage. Begin returns the positive writer
 * token, initializes the cursor and retains its own journal and selected graph.
 * The writer stays reserved until abort/publish, after an already completed
 * drain. Advance follows each actual copy. Object discovery, migration semantics
 * and closure of every layout user remain the owner's obligations.
 * The committed journal stays in the domain; the owner archives it with the
 * version before beginning another transaction. All APIs fit five BPF arguments.
 */
long long ebpfos_migration_begin(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 const struct ebpfos_drain_scan *, const struct ebpfos_migration_preparation *, struct ebpfos_migration_domain *);
int ebpfos_migration_advance(struct ebpfos_migration_cursor *, ebpfos_u64 token, ebpfos_u64 index);
/* A generated object copy claims before any source/target access and finishes
 * after its last store. Claim validates token and next index after reserving
 * the command phase. Finish consumes that claim, advances only on success,
 * and releases command ownership on success or migrator refusal. Abort,
 * publication and another copy cannot reuse the domain during these stores.
 * The claim owner alone calls finish; code retirement still waits for actual
 * invocation return. Object/reference closure remains the caller's duty. */
int ebpfos_migration_copy_claim(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *, ebpfos_u64 token, ebpfos_u64 index);
int ebpfos_migration_copy_finish(struct ebpfos_migration_cursor *, ebpfos_u64 token, ebpfos_u64 index, int error);
/* Abort reverses the domain's actual journal before releasing the writer, with
 * admission still closed. Neither abort nor publication accepts another journal
 * or selection. Both require the token returned by begin, retained by the
 * command/continuation, so delayed commands cannot act on a reused domain.
 * Abort/publish claim the command phase, then recheck the retained token;
 * another command cannot release/reuse the domain while either is in flight.
 * A refused inverse releases the command phase while retaining the inventory
 * writer for repair/retry. Generated stores use copy_claim/copy_finish as one owned
 * operation. Bare advance still requires the serialized legacy copy owner. */
int ebpfos_migration_abort(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *, ebpfos_u64 token, int error);
int ebpfos_migration_publish(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *, ebpfos_u64 token);
/* Composite owners retain their ready command through dependent metadata
 * stores. Prepare returns the positive retained token only after journal work
 * is complete; negative results confer no right to complete another command.
 * The winning invocation archives its journal, then alone calls complete once.
 * Complete publishes the binding / terminal phase and releases the writer.
 * No migration-domain or registration stores may follow complete. */
long long ebpfos_migration_abort_prepare(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *,ebpfos_u64 token,int error);
long long ebpfos_migration_publish_prepare(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *,ebpfos_u64 token);
/* Cold external registrations may need publication under the same reserved
 * writer. Claim validates completion and owns the publication command before
 * any external change. The owner then publishes its reversible code/effects
 * and calls ready, or undoes them and calls failed. Ready may select ABORTING
 * on a journal refusal; the owner must undo its external changes before
 * complete. No call to complete, or domain reuse, may precede those inverses.
 */
long long ebpfos_migration_publish_claim(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *,ebpfos_u64 token);
long long ebpfos_migration_publish_ready(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *,ebpfos_u64 token);
long long ebpfos_migration_publish_failed(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *,ebpfos_u64 token,int error);
/* Validate a retained ready command before its external inverse. Returns its
 * PUBLISHING/ABORTING phase, or a negative error; no state is changed. */
int ebpfos_migration_prepared(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *,ebpfos_u64 token);
int ebpfos_migration_complete(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *,ebpfos_u64 token);
#ifdef EBPFOS_TEST_MIGRATION_ABORT_HOLD
/* Diagnostic scheduling only; absent from production builds. */
void ebpfos_test_migration_abort_hold(ebpfos_u64 token);
#endif
#endif
