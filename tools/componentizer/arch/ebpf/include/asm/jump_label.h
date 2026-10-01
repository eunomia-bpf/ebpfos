/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_JUMP_LABEL_H
#define _ASM_EBPF_JUMP_LABEL_H

#include <linux/atomic.h>

struct jump_entry;

/* BPF has no text patching; read the key's current value. */
static __always_inline bool arch_static_branch(struct static_key *key, bool branch)
{
	return !!raw_atomic_read(&key->enabled) != branch;
}

static __always_inline bool arch_static_branch_jump(struct static_key *key, bool branch)
{
	return arch_static_branch(key, branch);
}

extern int arch_jump_entry_size(struct jump_entry *entry);

#endif
