/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_TRACING_SET_H
#define EBPFOS_COMPILED_TRACING_SET_H
#include "tracing.h"
#define EBPFOS_TRACING_SET_CAPACITY 8
enum ebpfos_tracing_set_state {
 EBPFOS_TRACING_SET_IDLE, EBPFOS_TRACING_SET_UPDATING,
 EBPFOS_TRACING_SET_RECOVERY, EBPFOS_TRACING_SET_REMOVING,
 EBPFOS_TRACING_SET_ABSENT, EBPFOS_TRACING_SET_BINDING,
 EBPFOS_TRACING_SET_BIND_RECOVERY
};
struct ebpfos_tracing_set {
 struct ebpfos_tracing_binding bindings[EBPFOS_TRACING_SET_CAPACITY];
 ebpfos_u64 epoch;
 unsigned count,state,applied;
 int failure;
 unsigned old_fds[EBPFOS_TRACING_SET_CAPACITY];
 ebpfos_u64 update_token;
 unsigned next_fds[EBPFOS_TRACING_SET_CAPACITY];
};
/* Fresh, exclusively owned storage starts absent at epoch zero. Its first
 * publication uses set_bind, including reversal of a failed initial prefix.
 * Never apply this initializer to a live or previously used journal: binding
 * epochs must survive removal and failed activation. */
#define EBPFOS_TRACING_SET_INITIALIZER(count_) \
 { .count=(count_), .state=EBPFOS_TRACING_SET_ABSENT }
/* One cold owner retains every descriptor. Each root has an immutable local
 * call graph and an unchanged shared-data contract. Publication is per root;
 * this is not atomic layout publication or a cross-root caller-view switch.
 * A refused member restores all previously changed roots. Failed recovery
 * retains its cursor and refuses another publication until recovery completes.
 * No ordinary source call reads this journal. */
int ebpfos_tracing_set_update(struct ebpfos_tracing_set *,const unsigned *,ebpfos_u64);
/* Compatible code-only updates may return between roots. Begin copies the
 * prepared targets into the exclusively owned journal. Each step uses the
 * retained token, publishes one root and waits for that root's old calls;
 * 1 means another root remains, 0 means the set epoch committed. A failure
 * retains RECOVERY and its prefix. Recover requires the same token. Tokens
 * advance even on abort, so a delayed step cannot act on a same-epoch retry.
 * The cold owner retains all old/new descriptors until commit or recovery.
 * Independent roots may temporarily use different compatible versions; this
 * does not provide atomic publication for changed layouts or shared policy. */
int ebpfos_tracing_set_update_begin(struct ebpfos_tracing_set *,const unsigned *,ebpfos_u64);
int ebpfos_tracing_set_update_step(struct ebpfos_tracing_set *,ebpfos_u64);
int ebpfos_tracing_set_update_recover(struct ebpfos_tracing_set *,ebpfos_u64);
/* Cancel reserves recovery without changing a binding. Reverse steps undo
 * one completed entry in reverse order: 1 retains a prefix, 0 finishes.
 * A refused inverse leaves the cursor and recovery exclusion in place.
 * Completed source work is never restored from a pre-update snapshot. */
int ebpfos_tracing_set_update_cancel(struct ebpfos_tracing_set *,ebpfos_u64);
int ebpfos_tracing_set_update_recover_step(struct ebpfos_tracing_set *,ebpfos_u64);
int ebpfos_tracing_set_recover_step(struct ebpfos_tracing_set *);
int ebpfos_tracing_set_recover(struct ebpfos_tracing_set *);
/* Removal proceeds in reverse registration order, one synchronous inverse
 * per step. Its cursor survives a refusal, including descriptor cleanup
 * refusal after detach. A completed removal advances the set epoch once.
 * Bind requires an absent set and prepared named/typed compatible entries;
 * a partial bind is removed before returning to ABSENT. Descriptor ownership
 * remains with one serialized cold owner through every operation. */
int ebpfos_tracing_set_remove_begin(struct ebpfos_tracing_set *,ebpfos_u64);
int ebpfos_tracing_set_remove_step(struct ebpfos_tracing_set *,ebpfos_u64);
int ebpfos_tracing_set_bind(struct ebpfos_tracing_set *,const unsigned *,unsigned,ebpfos_u64);
#endif
