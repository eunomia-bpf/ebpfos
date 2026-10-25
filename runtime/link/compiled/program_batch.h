/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_PROGRAM_BATCH_H
#define EBPFOS_COMPILED_PROGRAM_BATCH_H
#include "load.h"
/* Storage is chosen when compiling the component manager. It is not a
 * verifier limit or a bound on the module's source function count. */
#ifndef EBPFOS_PROGRAM_BATCH_CAPACITY
#define EBPFOS_PROGRAM_BATCH_CAPACITY 8
#endif
/* One serialized owner prepares unpublished candidates. Every successful
 * load belongs to this journal until release. Never record already-owned or
 * published descriptors here. Buffers/BTF/maps remain separately owned.
 * A failed load reverses its successful prefix. Failed close retains its
 * cursor and ownership for retry; another load is refused during recovery.
 * Epochs prevent delayed cleanup from closing a later descriptor incarnation. */
struct ebpfos_program_batch {
 unsigned fds[EBPFOS_PROGRAM_BATCH_CAPACITY];
 ebpfos_u64 epoch;
 unsigned count,recovering;
 int failure,cleanup_error;
};
int ebpfos_program_batch_load(struct ebpfos_program_batch *,ebpfos_u64,
 const struct ebpfos_program_description *,const struct bpf_insn *,
 const struct bpf_func_info *,const struct ebpfos_program_attachment *,
 const struct bpf_ebpfos_field_access *,unsigned);
int ebpfos_program_batch_release(struct ebpfos_program_batch *,ebpfos_u64);
/* Return the most recently loaded descriptor to another exclusive owner.
 * No close or publication is performed;
 * advancing the epoch prevents delayed preparation cleanup after handoff. */
int ebpfos_program_batch_take(struct ebpfos_program_batch *,ebpfos_u64);
#endif
