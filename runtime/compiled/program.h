/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_PROGRAM_H
#define EBPFOS_COMPILED_PROGRAM_H
#include "load.h"
#include "execution.h"
enum ebpfos_program_reference_state { EBPFOS_PROGRAM_EMPTY, EBPFOS_PROGRAM_PREPARED, EBPFOS_PROGRAM_PUBLISHED,
 EBPFOS_PROGRAM_MIGRATING };
struct ebpfos_program_owner { ebpfos_u64 next_handle; };
struct ebpfos_program_reference { ebpfos_u64 handle; unsigned int fd,state; };
/* One serialized cold owner retains each descriptor exclusively; references,
 * owner and prepared buffers are disjoint and stable. All publications of
 * these handles use this interface. A handle identifies one successful load,
 * never a reusable descriptor number. No operation runs on an ordinary call.
 * The owner supplies the complete affected entry/execution inventory and
 * closes or includes all external producers/aliases before retirement.
 * These functions close owned descriptors, not a physical reclamation proof. */
int ebpfos_program_reference_load(struct ebpfos_program_owner *,struct ebpfos_program_reference *,
 const struct ebpfos_program_description *,const struct bpf_insn *instructions,const struct bpf_func_info *functions);
struct ebpfos_attached_program_description {
 struct ebpfos_program_description program;
 struct ebpfos_program_attachment attachment;
};
/* Same exclusive descriptor/incarnation ownership, with the actual attached
 * verifier context supplied before load. This does not publish the link. */
int ebpfos_program_reference_load_attached(struct ebpfos_program_owner *,
 struct ebpfos_program_reference *,const struct ebpfos_attached_program_description *,
 const struct bpf_insn *,const struct bpf_func_info *);
int ebpfos_program_reference_publish(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 const struct ebpfos_drain_scan *,const struct ebpfos_link_scan *,struct ebpfos_program_reference *);
/* A published current binding cannot be released. A detached published
 * reference requires a complete fresh zero scan of its own handle under the
 * inventory writer. New-version execution need not drain. Unpublished
 * preparation can be discarded. A delayed command carries the load handle;
 * reuse cannot make it close a different program with the same numeric fd. */
int ebpfos_program_reference_release(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 const struct ebpfos_drain_scan *,struct ebpfos_program_reference *,ebpfos_u64 expected_handle);
/* Remove the current sole entry binding while closed and completely drained,
 * then close its descriptor in the same writer. The owner has already removed
 * external registrations/producers. Failure retains the closed binding. */
int ebpfos_program_reference_remove(struct ebpfos_execution_inventory *,struct ebpfos_entry_binding *,
 const struct ebpfos_drain_scan *,struct ebpfos_program_reference *,ebpfos_u64 expected_handle);
#endif
