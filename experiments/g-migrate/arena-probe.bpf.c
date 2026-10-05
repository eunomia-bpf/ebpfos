// SPDX-License-Identifier: GPL-2.0
/* Diagnostic: read two generated roots through Z's arena/root-map ABI. */
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
#define SEC(name) __attribute__((section(name), used))
#define __arena __attribute__((address_space(1)))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) value *name

struct {
	__uint(type, 33);
	__uint(map_flags, 1 << 10);
	__uint(max_entries, 1024);
} arena SEC(".maps");

struct {
	__uint(type, 1);
	__uint(max_entries, 1024);
	__type(key, u64);
	__type(value, u32);
} z_component_roots SEC(".maps");

static void *(*const map_lookup)(void *, const void *) = (void *)1;

static __attribute__((always_inline)) u8 __arena *arena_address(u64 offset)
{
	u8 __arena *address = (void __arena *)offset;

	/* Upstream arena address-space cast emitted by Z's LLVM pass. */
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

#ifndef G_ARENA_LIBRARY
static __attribute__((noinline)) u32 digest(u64 handle)
{
	u32 *offset = map_lookup(&z_component_roots, &handle);
	u8 __arena *root;
	u32 sum = 0;

	if (!offset || !*offset)
		return 0;
	root = arena_address(*offset);
#pragma unroll
	for (int i = 0; i < 16; i++)
		sum = sum * 33 + root[i];
	return sum;
}

#ifdef G_VERSION_PROBE
#ifndef G_VERSION_HEADER
#define G_VERSION_HEADER "eventfd-upgrade-bpf.h"
#endif
#include G_VERSION_HEADER
#if GM_ADDED_SIZE != 8 || (GM_OBSERVED_SIZE != 4 && GM_OBSERVED_SIZE != 8)
#error "version probe expects an eight-byte addition and four/eight-byte copied field"
#endif
static __attribute__((always_inline)) u64 observed(u8 __arena *root)
{
#if GM_OBSERVED_SIZE == 4
	return *(u32 __arena *)(root + GM_OBSERVED_OFFSET);
#else
	return *(u64 __arena *)(root + GM_OBSERVED_OFFSET);
#endif
}

static __attribute__((always_inline)) void set_observed(u8 __arena *root, u64 value)
{
#if GM_OBSERVED_SIZE == 4
	*(u32 __arena *)(root + GM_OBSERVED_OFFSET) = (u32)value;
#else
	*(u64 __arena *)(root + GM_OBSERVED_OFFSET) = value;
#endif
}

static __attribute__((always_inline)) u8 __arena *version_root(void)
{
	u64 handle = 1003;
	u32 *offset = map_lookup(&z_component_roots, &handle);

	if (!offset || !*offset)
		return 0;
#ifdef GM_OWNER_POINTER_OFFSET
	u64 owner_handle = 1004;
	u32 *owner_offset = map_lookup(&z_component_roots, &owner_handle);
	u64 start;

	if (!owner_offset || !*owner_offset)
		return 0;
	start = *(u64 __arena *)(arena_address(*owner_offset) +
				 GM_OWNER_POINTER_OFFSET);
	if (*offset < start || *offset - start >= 4096 ||
	    (*offset - start) % GM_NEW_SIZE)
		return 0;
#endif
	return arena_address(*offset);
}

SEC("syscall") int g_version_probe(void *ctx)
{
	u8 __arena *root;
	u64 added, copied;

	asm volatile("" : : "r"(&arena) : "memory");
	root = version_root();
	if (!root)
		return 0;
	added = *(u64 __arena *)(root + GM_ADDED_OFFSET);
	copied = observed(root);
	return (u32)(added ^ copied);
}

SEC("syscall") int g_version_mutate(void *ctx)
{
	u8 __arena *root;
	u64 added, copied;

	asm volatile("" : : "r"(&arena) : "memory");
	root = version_root();
	if (!root)
		return 0;
	added = *(u64 __arena *)(root + GM_ADDED_OFFSET) + 1;
	copied = observed(root) + 1;
	*(u64 __arena *)(root + GM_ADDED_OFFSET) = added;
	set_observed(root, copied);
	return (u32)(added ^ copied);
}
#else
SEC("syscall") int g_arena_probe(void *ctx)
{
	/* Bind the arena map before the upstream address-space cast. */
	asm volatile("" : : "r"(&arena) : "memory");
	return digest(1001) ^ digest(1002);
}
#endif

char g_arena_license[] SEC("license") = "GPL";
#endif
