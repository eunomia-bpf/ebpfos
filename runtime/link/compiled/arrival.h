/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_ARRIVAL_H
#define EBPFOS_COMPILED_ARRIVAL_H
#include "execution.h"
/* Stable handover storage for an operation that has not entered its source
 * closure. These are two typed scalar argument values, never pointer authority
 * or a partially executed continuation. The owner supplies record membership,
 * allocation lifetime and the meaning/type of each operation and argument. */
struct ebpfos_arrival_arguments { ebpfos_u64 first, second; };
enum ebpfos_arrival_state { EBPFOS_ARRIVAL_EMPTY, EBPFOS_ARRIVAL_WAITING,
 EBPFOS_ARRIVAL_CLAIMED, EBPFOS_ARRIVAL_DONE };
struct ebpfos_arrival_record {
 struct ebpfos_arrival_arguments arguments;
 ebpfos_u64 operation, acceptance, claimant;
 unsigned int state;
};
/* All transitions use the same inventory writer as entry publication. The
 * input arguments are stable throughout accept. Busy records refuse before
 * changing their conserved operation. A positive acceptance/claim token is
 * unique until the writer's existing overflow refusal. No source call uses
 * these operations; the entry owner claims once, after reserving its execution
 * segment, and retains both tokens until the operation completes. Once source
 * work starts, a claimed operation is never reset or taken over: interrupted
 * owners must finish or use an independently justified source continuation.
 * A pending bound claim can return to waiting through defer_bound. */
long long ebpfos_arrival_accept(struct ebpfos_execution_inventory *, struct ebpfos_arrival_record *,
 ebpfos_u64 operation, const struct ebpfos_arrival_arguments *);
long long ebpfos_arrival_claim(struct ebpfos_execution_inventory *, struct ebpfos_arrival_record *,
 ebpfos_u64 acceptance);
int ebpfos_arrival_complete(struct ebpfos_execution_inventory *, struct ebpfos_arrival_record *,
 ebpfos_u64 claimant);
struct ebpfos_arrival_entry { ebpfos_u64 acceptance; unsigned int kind; };
/* Dispatch carries the acceptance saved when that operation was accepted;
 * reading a recycled record's current acceptance would select another owner.
 * Reserve the bound pending execution segment and claim that exact operation
 * in one writer interval. Failure changes neither record nor execution slot.
 * A positive return is the claimant token and the reserved execution ticket.
 * Both name this same writer interval; the owner retains it for execution_change.
 * Inventory, slot, binding and operation have one stable association, valid
 * nonoverlapping storage and owner-supplied context/entry authority. */
long long ebpfos_arrival_begin_bound(struct ebpfos_execution_inventory *,struct ebpfos_execution_slot *,
 struct ebpfos_entry_binding *,struct ebpfos_arrival_record *,const struct ebpfos_arrival_entry *);
/* The source entry has returned its terminal result. Validate the retained
 * bound claim and execution ticket before completing either record; release
 * the execution holder and mark the input done in one writer interval.
 * A failed finish changes neither record. Retry this finish, never the source
 * effect, after a writer refusal. A matching completed pair returns EALREADY.
 * Membership, lifetime and disjoint storage are supplied by the entry owner. */
int ebpfos_arrival_complete_bound(struct ebpfos_execution_inventory *,struct ebpfos_execution_slot *,
 struct ebpfos_arrival_record *,ebpfos_u64 claimant);
/* Return an accepted input to waiting only before its source entry starts.
 * Validate the bound claim and pending reservation under one writer; retain
 * acceptance, operation and arguments, clear claimant and execution holder.
 * Executing/saved segments refuse. Entry owners mark executing before calling
 * source code and keep this pair's membership/lifetime/association stable.
 * The deferred owner relinquishes the input; a later dispatch obtains a new
 * claimant/reservation ticket. Failure changes neither record. */
int ebpfos_arrival_defer_bound(struct ebpfos_execution_inventory *,struct ebpfos_execution_slot *,
 struct ebpfos_arrival_record *,ebpfos_u64 claimant);
#endif
