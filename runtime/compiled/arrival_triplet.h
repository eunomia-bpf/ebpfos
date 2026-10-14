/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_ARRIVAL_TRIPLET_H
#define EBPFOS_COMPILED_ARRIVAL_TRIPLET_H
#include "arrival.h"
/* Three scalar words: no pointer authority or executing continuation. Existing
 * lifecycle operations act on base and retain third. Only accept_triplet
 * initializes this complete payload, under the same inventory writer. */
struct ebpfos_arrival_triplet_arguments {struct ebpfos_arrival_arguments base;ebpfos_u64 third;};
struct ebpfos_arrival_triplet_record {struct ebpfos_arrival_record base;ebpfos_u64 third;};
long long ebpfos_arrival_accept_triplet(struct ebpfos_execution_inventory *,
 struct ebpfos_arrival_triplet_record *,ebpfos_u64 operation,
 const struct ebpfos_arrival_triplet_arguments *);
#endif
