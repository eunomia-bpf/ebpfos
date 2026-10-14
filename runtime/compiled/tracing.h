/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_TRACING_H
#define EBPFOS_COMPILED_TRACING_H
#include "load.h"
enum ebpfos_tracing_state { EBPFOS_TRACING_EMPTY,EBPFOS_TRACING_BOUND,EBPFOS_TRACING_UPDATING,
 EBPFOS_TRACING_REMOVING,EBPFOS_TRACING_DETACHED };
struct ebpfos_tracing_binding {
 ebpfos_u64 epoch;
 unsigned int link_fd,program_fd,pending_fd,state;
};
/* One serialized cold owner retains binding, link and both program FDs.
 * Programs are already admitted against the same target/context and compatible
 * source/type/state graph. No ordinary component call inspects this journal.
 * Attach returns the owned link FD; refusal leaves the binding unchanged. */
int ebpfos_tracing_bind(struct ebpfos_tracing_binding *,unsigned int program_fd,
 unsigned int expected_type);
/* Code-only publication. The journal distinguishes the in-progress candidate
 * from the last fully quiesced epoch. Failed preparation preserves the old
 * registration; success commits only after L1 has drained the old callback.
 * This permits old/new immutable implementations during the grace period;
 * it is not the entry closure needed for layout migration or shared changes. */
int ebpfos_tracing_update(struct ebpfos_tracing_binding *,unsigned int new_program_fd,
 ebpfos_u64 expected_epoch);
/* Inverse of registration, for the current epoch only. Descriptor cleanup
 * follows completed callback quiescence. A cleanup refusal retains DETACHED
 * and the descriptor for retry; it never reactivates an old registration.
 * Epochs survive removal, so a stale inverse cannot remove a later binding. */
int ebpfos_tracing_remove(struct ebpfos_tracing_binding *,ebpfos_u64 expected_epoch);
#endif
