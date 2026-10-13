/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_MIGRATION_H
#define EBPFOS_COMPILED_MIGRATION_H
#include "effects.h"
enum ebpfos_migration_phase { EBPFOS_MIGRATION_IDLE, EBPFOS_MIGRATION_COPYING,
 EBPFOS_MIGRATION_ABORTED, EBPFOS_MIGRATION_PUBLISHED,
 EBPFOS_MIGRATION_ABORTING, EBPFOS_MIGRATION_PUBLISHING };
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
/* Abort reverses the domain's actual journal before releasing the writer, with
 * admission still closed. Neither abort nor publication accepts another journal
 * or selection. Both require the token returned by begin, retained by the
 * command/continuation, so delayed commands cannot act on a reused domain.
 * Abort/publish claim the command phase, then recheck the retained token;
 * another command cannot release/reuse the domain while either is in flight.
 * A refused inverse releases the command phase while retaining the inventory
 * writer for repair/retry. The owner still serializes actual copy/advance;
 * this command exclusion does not make generated stores concurrent-safe. */
int ebpfos_migration_abort(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *, ebpfos_u64 token, int error);
int ebpfos_migration_publish(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 struct ebpfos_migration_domain *, ebpfos_u64 token);
#ifdef EBPFOS_TEST_MIGRATION_ABORT_HOLD
/* Diagnostic scheduling only; absent from production builds. */
void ebpfos_test_migration_abort_hold(ebpfos_u64 token);
#endif
#endif
