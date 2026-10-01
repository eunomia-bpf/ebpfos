// SPDX-License-Identifier: GPL-2.0
/* Per-component arena roots. The key is the route frame's object handle. */
typedef unsigned int u32;
typedef unsigned long long u64;
#define SEC(name) __attribute__((section(name), used))
#define __arena __attribute__((address_space(1)))
#define __ksym __attribute__((section(".ksyms")))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) value *name

struct {
	__uint(type, 33); /* BPF_MAP_TYPE_ARENA */
	__uint(map_flags, 1 << 10); /* BPF_F_MMAPABLE; never exposed to userspace */
	__uint(max_entries, 1024); /* pages in this component's arena */
} arena SEC(".maps");

struct {
	__uint(type, 1); /* BPF_MAP_TYPE_HASH */
	__uint(max_entries, 1024);
	__type(key, u64);
	__type(value, u32); /* arena offset, never a native pointer */
} z_component_roots SEC(".maps");

static void *(*const map_lookup)(void *, const void *) = (void *)1;
static long (*const map_update)(void *, const void *, const void *, u64) = (void *)2;
static long (*const map_delete)(void *, const void *) = (void *)3;
extern void __arena *bpf_arena_alloc_pages(void *, void __arena *, u32, int, u64)
	__ksym;
extern void bpf_arena_free_pages(void *, void __arena *, u32) __ksym;

/* Zero denotes absence; arena allocations are page aligned. */
__attribute__((noinline)) u64 z_component_arena_root_offset(u64 handle)
{
	u32 *offset = map_lookup(&z_component_roots, &handle);

	return offset ? *offset : 0;
}

/* Called by a generated migration or initial-state entry before routing. */
__attribute__((noinline)) int z_component_arena_create(u64 handle)
{
	void __arena *page;
	u32 offset;
	long error;

	if (!handle)
		return -22;
	if (map_lookup(&z_component_roots, &handle))
		return 0;
	page = bpf_arena_alloc_pages(&arena, (void __arena *)0,
				     1, -1, 0);
	if (!page)
		return -12;
	offset = (u32)(u64)page;
	/* Offset zero is a valid first arena page. Keep it as the component's
	 * guard page so zero can mean "no root" in the handle table. */
	if (!offset) {
		page = bpf_arena_alloc_pages(&arena, (void __arena *)0, 1, -1, 0);
		if (!page)
			return -12;
		offset = (u32)(u64)page;
	}
	error = map_update(&z_component_roots, &handle, &offset, 1);
	if (error)
		bpf_arena_free_pages(&arena, page, 1);
	return (int)error;
}

__attribute__((noinline)) int z_component_arena_remove(u64 handle)
{
	u32 *offset = map_lookup(&z_component_roots, &handle);
	void __arena *page;
	long error;

	if (!offset)
		return -2;
	page = (void __arena *)(u64)*offset;
	error = map_delete(&z_component_roots, &handle);
	if (!error)
		bpf_arena_free_pages(&arena, page, 1);
	return (int)error;
}

char z_component_license[] SEC("license") = "GPL";
