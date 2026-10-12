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
 * segment, and retains both tokens until the operation completes. A claimed
 * operation is never reset or taken over: interrupted owners must finish or
 * use an independently justified source continuation. */
long long ebpfos_arrival_accept(struct ebpfos_execution_inventory *, struct ebpfos_arrival_record *,
 ebpfos_u64 operation, const struct ebpfos_arrival_arguments *);
long long ebpfos_arrival_claim(struct ebpfos_execution_inventory *, struct ebpfos_arrival_record *,
 ebpfos_u64 acceptance);
int ebpfos_arrival_complete(struct ebpfos_execution_inventory *, struct ebpfos_arrival_record *,
 ebpfos_u64 claimant);
#endif
