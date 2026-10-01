// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __arena __attribute__((address_space(1)))
typedef unsigned int u32;
typedef unsigned long long u64;
typedef unsigned char u8;

#define ARENA_BASE (1ULL << 44)

struct __kfifo {
	u32 in;
	u32 out;
	u32 mask;
	u32 esize;
	void *data;
};

struct {
	__uint(type, 33); /* BPF_MAP_TYPE_ARENA */
	__uint(map_flags, 1 << 10); /* BPF_F_MMAPABLE */
	__uint(max_entries, 1);
} arena SEC(".maps");

extern void __arena *bpf_arena_alloc_pages(void *map, void __arena *addr,
					   u32 count, int node, u64 flags)
	__attribute__((section(".ksyms")));
extern void __kfifo_skip_r(struct __kfifo *fifo, unsigned long recsize);

static __attribute__((always_inline)) void __arena *arena_cast(void __arena *ptr)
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

SEC("syscall/kfifo_pointer_probe")
int kfifo_pointer_probe(struct request *request)
{
	struct __kfifo __arena *fifo;
	u8 __arena *data;

	if (request->method == 1) {
		fifo = bpf_arena_alloc_pages(&arena,
			(void __arena *)ARENA_BASE, 1, -1, 0);
		if (!fifo)
			return 1;
		fifo = arena_cast(fifo);
		data = arena_cast((void __arena *)(ARENA_BASE + 128));
		fifo->in = 3;
		fifo->out = 0;
		fifo->mask = 7;
		fifo->esize = 1;
		fifo->data = (void *)(ARENA_BASE + 128);
		data[0] = 2;
		return 0;
	}
	if (request->method == 2) {
		asm volatile("" : : "r"(&arena) : "memory");
		fifo = arena_cast((void __arena *)ARENA_BASE);
		__kfifo_skip_r((struct __kfifo *)fifo, 1);
		return (int)fifo->out;
	}
	return 99;
}

char LICENSE[] SEC("license") = "GPL";
