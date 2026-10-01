// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __arena __attribute__((address_space(1)))
typedef unsigned int u32;
typedef unsigned long long u64;

#define ARENA_BASE (1ULL << 44)

struct {
	__uint(type, 33); /* BPF_MAP_TYPE_ARENA */
	__uint(map_flags, 1 << 10); /* BPF_F_MMAPABLE */
	__uint(max_entries, 1);
} arena SEC(".maps");

extern void __arena *bpf_arena_alloc_pages(void *map, void __arena *addr,
					   u32 count, int node, u64 flags)
	__attribute__((section(".ksyms")));

static __attribute__((always_inline)) u64 __arena *arena_word(u64 __arena *ptr)
{
	/* The upstream BPF_ADDR_SPACE_CAST used by the existing arena probes. */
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
		     ".short 1; .long 1" : [r] "+r"(ptr));
	return ptr;
}

SEC("syscall/arena_writer")
int arena_writer(void *ctx)
{
	u64 __arena *ptr = bpf_arena_alloc_pages(&arena,
		(void __arena *)ARENA_BASE, 1, -1, 0);

	(void)ctx;
	if (!ptr)
		return 1;
	ptr = arena_word(ptr);
	*ptr = 11;
	return 0;
}

SEC("syscall/arena_reader")
int arena_reader(void *ctx)
{
	u64 __arena *ptr;

	(void)ctx;
	/* Bind this independently loaded program to the same arena map. */
	asm volatile("" : : "r"(&arena) : "memory");
	ptr = arena_word((void __arena *)ARENA_BASE);
	if (*ptr != 11)
		return 2;
	*ptr += 2;
	return *ptr == 13 ? 0 : 3;
}

struct method_request {
	u32 method;
};

SEC("syscall/arena_multiplexed")
int arena_multiplexed(struct method_request *request)
{
	u64 __arena *ptr;

	if (request->method == 1) {
		ptr = bpf_arena_alloc_pages(&arena,
			(void __arena *)ARENA_BASE, 1, -1, 0);
		if (!ptr)
			return 1;
		ptr = arena_word(ptr);
		*ptr = 11;
		return 0;
	}
	if (request->method == 2) {
		asm volatile("" : : "r"(&arena) : "memory");
		ptr = arena_word((void __arena *)ARENA_BASE);
		if (*ptr != 11)
			return 2;
		*ptr += 2;
		return *ptr == 13 ? 0 : 3;
	}
	return 4;
}

char LICENSE[] SEC("license") = "GPL";
