// SPDX-License-Identifier: GPL-2.0
/* Checks the stock verifier's arena allocation and scalar root-offset path. */
#include "../../tools/componentizer/arena_roots.bpf.c"

static __attribute__((always_inline)) void __arena *arena_address(u64 offset)
{
	void __arena *address = (void __arena *)offset;

	/* Same upstream arena cast emitted by the LLVM ownership pass. */
	asm volatile(".byte 0xbf; .ifc %[r], r0; .byte 0x00; .endif; "
		     ".ifc %[r], r1; .byte 0x11; .endif; "
		     ".ifc %[r], r2; .byte 0x22; .endif; "
		     ".ifc %[r], r3; .byte 0x33; .endif; "
		     ".ifc %[r], r4; .byte 0x44; .endif; "
		     ".ifc %[r], r5; .byte 0x55; .endif; "
		     ".ifc %[r], r6; .byte 0x66; .endif; "
		     ".ifc %[r], r7; .byte 0x77; .endif; "
		     ".ifc %[r], r8; .byte 0x88; .endif; "
		     ".ifc %[r], r9; .byte 0x99; .endif; "
		     ".short 1; .long 1" : [r] "+r"(address));
	return address;
}

SEC("syscall") int z_arena_root_probe(void *ctx)
{
	u64 offset;
	u64 __arena *value;

	if (z_component_arena_create(42))
		return 1;
	offset = z_component_arena_root_offset(42);
	if (!offset)
		return 2;
	value = arena_address(offset);
	*value = 0xeffec7;
	if (*value != 0xeffec7)
		return 4;
	if (z_component_arena_remove(42))
		return 3;
	return 0;
}
