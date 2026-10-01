// SPDX-License-Identifier: GPL-2.0-only
/* Admission and persistence probe. This is not a brd data path. */
#define __arena __attribute__((address_space(1)))
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;
typedef unsigned long long u64;

struct {
	int (*type)[33];
	int (*map_flags)[1 << 10];
	int (*max_entries)[64];
} arena SEC(".maps");

extern void __arena *bpf_arena_alloc_pages(void *, void __arena *,
						   u32, int, u64)
	__attribute__((section(".ksyms")));

struct brd_state {
	u64 page_count;
	u32 number;
};

SEC("syscall") int fixed_root(void *ctx)
{
	/* The loader gives this arena a 1<<44 user base on x86-64. */
	volatile u64 root_addr = (1ULL << 44) + 4096;
	struct brd_state __arena *root =
		(struct brd_state __arena *)(void *)(u64)root_addr;
	void __arena *new_page;

	(void)ctx;
	new_page = bpf_arena_alloc_pages(&arena, root, 1, -1, 0);
	if (new_page)
		root->page_count = 7;
	return root->page_count == 7 ? 0 : 1;
}

char LICENSE[] SEC("license") = "GPL";
