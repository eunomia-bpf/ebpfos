// SPDX-License-Identifier: GPL-2.0-only
/* Verifier probe for the shared arch port's dynamic arena copy routines. */
#define __always_inline inline __attribute__((always_inline))
typedef unsigned long __kernel_size_t;
typedef unsigned int u32;
typedef unsigned long long u64;
#include "../../../tools/componentizer/arch/ebpf/include/asm/string.h"
#define SEC(name) __attribute__((section(name), used))

struct {
	int (*type)[33]; /* BPF_MAP_TYPE_ARENA */
	int (*map_flags)[1 << 10]; /* BPF_F_MMAPABLE */
	int (*max_entries)[64];
} arena SEC(".maps");

extern void __ebpfos_arena *bpf_arena_alloc_pages(void *,
	void __ebpfos_arena *, u32, int, u64)
	__attribute__((section(".ksyms")));
extern void bpf_arena_free_pages(void *, void __ebpfos_arena *, u32)
	__attribute__((section(".ksyms")));

volatile u32 copy_bytes = 63;

SEC("syscall") int arena_string_probe(void *ctx)
{
	char stack[64] = { 1, 2, 3 };
	void __ebpfos_arena *page;
	u32 n = copy_bytes & 63;
	int error = 0;

	(void)ctx;
	page = bpf_arena_alloc_pages(&arena, 0, 1, -1, 0);
	if (!page)
		return 1;
	ebpfos_arena_copy_in(page, stack, n);
	ebpfos_arena_copy_out(stack, page, n);
	if (n && stack[0] != 1)
		error = 2;
	ebpfos_arena_memset(page, 0, n);
	bpf_arena_free_pages(&arena, page, 1);
	return error;
}

char LICENSE[] SEC("license") = "GPL";
