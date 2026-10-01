// SPDX-License-Identifier: GPL-2.0
/* Checks the stock verifier's arena allocation and scalar root-offset path. */
#include "../../tools/componentizer/arena_roots.bpf.c"

SEC("syscall") int z_arena_root_probe(void *ctx)
{
	u64 offset;

	if (z_component_arena_create(42))
		return 1;
	offset = z_component_arena_root_offset(42);
	if (!offset)
		return 2;
	if (z_component_arena_remove(42))
		return 3;
	return 0;
}
