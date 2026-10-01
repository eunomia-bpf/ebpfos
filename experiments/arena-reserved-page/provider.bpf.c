// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __arena __attribute__((address_space(1)))
typedef unsigned int u32;
typedef unsigned long long u64;

#define ARENA_BASE (1ULL << 44)
#define GUARD_PAGE (ARENA_BASE + 4096)

struct {
	__uint(type, 33); /* BPF_MAP_TYPE_ARENA */
	__uint(map_flags, 1 << 10); /* BPF_F_MMAPABLE */
	__uint(max_entries, 2);
} arena SEC(".maps");

extern void __arena *bpf_arena_alloc_pages(void *map, void __arena *addr,
					   u32 count, int node, u64 flags)
	__attribute__((section(".ksyms")));
extern int bpf_arena_reserve_pages(void *map, void __arena *addr, u32 count)
	__attribute__((section(".ksyms")));

static __attribute__((always_inline)) volatile u64 __arena *arena_word(void __arena *ptr)
{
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

struct request {
	u32 method;
};

SEC("syscall/reserved_guard")
int reserved_guard(struct request *request)
{
	volatile u64 __arena *word;
	void __arena *page;

	if (request->method == 1)
		return bpf_arena_reserve_pages(&arena,
			(void __arena *)GUARD_PAGE, 1);
	if (request->method == 4) {
		page = bpf_arena_alloc_pages(&arena,
			(void __arena *)GUARD_PAGE, 1, -1, 0);
		return page ? 1 : 0;
	}
	if (request->method == 5) {
		page = bpf_arena_alloc_pages(&arena,
			(void __arena *)ARENA_BASE, 1, -1, 0);
		if (!page)
			return 1;
		word = arena_word(page);
		*word = 41;
		return (int)*word;
	}
	asm volatile("" : : "r"(&arena) : "memory");
	word = arena_word((void __arena *)GUARD_PAGE);
	if (request->method == 2)
		return (int)*word;
	if (request->method == 3) {
		*word = 77;
		return (int)*word;
	}
	return 99;
}

char LICENSE[] SEC("license") = "GPL";
