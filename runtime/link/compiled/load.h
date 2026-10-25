/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_LOAD_H
#define EBPFOS_COMPILED_LOAD_H
#include "link.h"
#include <linux/bpf.h>
/* Immutable prepared image. The owner retains the BTF descriptor, complete
 * relocated instructions and function descriptions through load. This is
 * preparation, not verification evidence; the stock loader checks the image.
 * Borrowed buffers are nonoverlapping and cover the declared counts/sizes.
 * No instructions, prototypes or limits are changed by the runtime. */
struct ebpfos_program_description {
 unsigned int type,flags,instructions,btf_fd,functions,log_size,log_level;
 /* The stock verifier writes logs through a userspace address even when
  * sys_bpf reads the load attributes from kernel memory. Zero disables logs.
  * The invoking process owns this optional buffer through the syscall.
  * Compiled code passes this address as a scalar and never dereferences it. */
 unsigned long long log_user_address;
};
int ebpfos_program_load(const struct ebpfos_program_description *,const struct bpf_insn *instructions,
 const struct bpf_func_info *functions);
/* A prepared attachment is part of PROG_LOAD's verifier context. attach_fd
 * is the stock union slot: a target program or a module BTF descriptor,
 * according to program/attachment type; zero selects vmlinux BTF. The kernel
 * checks the target prototype and context. This supplies no pointer authority
 * beyond that attachment and does not publish a link. */
struct ebpfos_program_attachment {
 unsigned int expected_type,btf_id,attach_fd;
};
int ebpfos_program_load_attached(const struct ebpfos_program_description *,
 const struct bpf_insn *,const struct bpf_func_info *,
 const struct ebpfos_program_attachment *);
/* Per-function source write authority, bound to the final func_info ordering
 * before load. The kernel checks every record and active function; this does
 * not union permissions or infer ownership from a component name. */
int ebpfos_program_load_fields(const struct ebpfos_program_description *,
 const struct bpf_insn *,const struct bpf_func_info *,
 const struct ebpfos_program_attachment *,
 const struct bpf_ebpfos_field_access *,unsigned int count);
/* Cold registration through the stock tracing link API. The returned link
 * owns the attachment until close. Close removes a registration; it is not a
 * whole-component drain or a state migration. */
int ebpfos_program_attach_tracing(unsigned int program_fd,
 unsigned int expected_type,unsigned long long cookie);
/* Bind a verified extension to a BTF function in a retained BPF program.
 * The loader checks the callable prototype against this same target during
 * PROG_LOAD. The owner checks symbol/layout versions before publication and
 * excludes every affected caller while changing several bindings. This is a
 * direct BPF-to-BPF binding, with no native function or call-path lookup.
 * Closing the returned link reverses this binding; it does not drain callers.
 */
int ebpfos_program_attach_extension(unsigned int program_fd,
 unsigned int target_fd,unsigned int target_btf_id);
/* L1 synchronous tracing update, with the currently retained program as the
 * expected old target. Both FDs remain exclusively owned through completion.
 * For matching non-sleepable native-target tracing contexts, success means
 * new entries are published and every old callback has returned. Failure
 * retains the old link. This is code publication, not a layout/effect proof;
 * the owner validates its component graph and state before invoking it. */
int ebpfos_program_update_tracing(unsigned int link_fd,unsigned int new_program_fd,
 unsigned int old_program_fd);
/* Synchronously undo a native non-sleepable tracing registration. The link
 * FD remains owned and open, but cannot be updated back into a live binding.
 * Success includes callback quiescence; repeated detach is harmless. */
int ebpfos_program_detach_tracing(unsigned int link_fd);
/* Publish link removal independently of final descriptor release. For a BPF
 * extension this synchronously unpatches its exact direct-code registration;
 * complete execution drain and retained code references remain the owner's
 * obligations. A later close only releases the owned descriptor. */
int ebpfos_program_detach_link(unsigned int link_fd);
/* Only the reference owner may close. Live call/entry references and complete
 * quiescence are the publisher's obligations; close is not a drain primitive. */
int ebpfos_program_close(unsigned int fd);
#endif
