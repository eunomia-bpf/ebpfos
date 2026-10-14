/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_TRACING_SET_H
#define EBPFOS_COMPILED_TRACING_SET_H
#include "tracing.h"
#define EBPFOS_TRACING_SET_CAPACITY 8
enum ebpfos_tracing_set_state { EBPFOS_TRACING_SET_IDLE,EBPFOS_TRACING_SET_UPDATING,EBPFOS_TRACING_SET_RECOVERY };
struct ebpfos_tracing_set {
 struct ebpfos_tracing_binding bindings[EBPFOS_TRACING_SET_CAPACITY];
 ebpfos_u64 epoch;
 unsigned count,state,applied;
 int failure;
 unsigned old_fds[EBPFOS_TRACING_SET_CAPACITY];
};
/* One cold owner retains every descriptor. Each root has an immutable local
 * call graph and an unchanged shared-data contract. Publication is per root;
 * this is not atomic layout publication or a cross-root caller-view switch.
 * A refused member restores all previously changed roots. Failed recovery
 * retains its cursor and refuses another publication until recovery completes.
 * No ordinary source call reads this journal. */
int ebpfos_tracing_set_update(struct ebpfos_tracing_set *,const unsigned *,ebpfos_u64);
int ebpfos_tracing_set_recover(struct ebpfos_tracing_set *);
#endif
