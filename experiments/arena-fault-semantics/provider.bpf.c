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
extern void bpf_arena_free_pages(void *map, void __arena *ptr, u32 count)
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

SEC("syscall/arena_fault_probe")
int arena_fault_probe(struct request *request)
{
	volatile u64 __arena *word;

	if (request->method == 3 || request->method == 8) {
		word = bpf_arena_alloc_pages(&arena,
			(void __arena *)ARENA_BASE, 1, -1, 0);
		if (!word)
			return 99;
		word = arena_word((void __arena *)word);
		return (int)*word;
	}
	if (request->method == 9) {
		void __arena *page;

		/* Retire the page left by method 8, then test the raw return. */
		bpf_arena_free_pages(&arena, (void __arena *)ARENA_BASE, 1);
		page = bpf_arena_alloc_pages(&arena,
			(void __arena *)ARENA_BASE, 1, -1, 0);
		if (!page)
			return 1;
		bpf_arena_free_pages(&arena, page, 1);
		page = bpf_arena_alloc_pages(&arena,
			(void __arena *)ARENA_BASE, 1, -1, 0);
		return page ? 0 : 2;
	}
	asm volatile("" : : "r"(&arena) : "memory");
	word = arena_word((void __arena *)ARENA_BASE);
	if (request->method == 1)
		return (int)*word;
	if (request->method == 2) {
		*word = 37;
		return (int)*word;
	}
	if (request->method == 4) {
		*word = 41;
		return (int)*word;
	}
	if (request->method == 5) {
#ifdef FREE_CASTED
		bpf_arena_free_pages(&arena, (void __arena *)word, 1);
#else
		bpf_arena_free_pages(&arena, (void __arena *)ARENA_BASE, 1);
#endif
		return 0;
	}
	if (request->method == 6)
		return (int)*word;
	if (request->method == 7) {
		*word = 59;
		return (int)*word;
	}
	return 98;
}

char LICENSE[] SEC("license") = "GPL";
