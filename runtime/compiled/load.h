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
/* Only the reference owner may close. Live call/entry references and complete
 * quiescence are the publisher's obligations; close is not a drain primitive. */
int ebpfos_program_close(unsigned int fd);
#endif
