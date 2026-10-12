/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_MIGRATION_H
#define EBPFOS_COMPILED_MIGRATION_H
#include "effects.h"
enum ebpfos_migration_phase { EBPFOS_MIGRATION_IDLE, EBPFOS_MIGRATION_COPYING,
 EBPFOS_MIGRATION_ABORTED, EBPFOS_MIGRATION_PUBLISHED };
struct ebpfos_migration_cursor {
 ebpfos_u64 token, retiring_version, expected, completed;
 unsigned int phase;
 int error;
};
/* The registry and migration progress have the same exclusion and lifetime. */
struct ebpfos_migration_domain {
 struct ebpfos_migration_cursor cursor;
 struct ebpfos_effect_registry exports;
};
/* The owner prepares admitted typed callers/migrators, complete object/user
 * inventories and disjoint inactive storage. Begin returns the positive writer
 * token, not an output pointer. On success the writer remains reserved until
 * abort/publish; therefore begin requires an already completed drain, and no
 * operation needed for drain progress occurs under this reservation.
 * The owner initializes its private cursor from this token and advances only
 * after each actual migration returns. This cursor does not discover objects
 * or prove migration semantics. Code-version publication names the entire
 * prepared code/type graph; the owner closes every user of the changed layout.
 */
long long ebpfos_migration_begin(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 const struct ebpfos_drain_scan *, const struct ebpfos_link_scan *);
int ebpfos_migration_advance(struct ebpfos_migration_cursor *, ebpfos_u64 token, ebpfos_u64 index);
/* The owner supplies the same ledger used for this transaction. Abort first
 * reverses its applied export changes, then discards permission to publish
 * inactive storage and releases the writer with admission still closed.
 * An unavailable inverse leaves the cursor and writer reserved for repair and
 * retry; returning an error never grants permission to reopen a partial graph. */
int ebpfos_migration_abort(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 struct ebpfos_effect_ledger *, struct ebpfos_migration_domain *, int error);
int ebpfos_migration_publish(struct ebpfos_execution_inventory *, struct ebpfos_entry_binding *,
 const struct ebpfos_link_scan *, struct ebpfos_effect_ledger *, struct ebpfos_migration_domain *);
#endif
