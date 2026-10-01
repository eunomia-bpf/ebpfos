/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_STRING_H
#define _ASM_EBPF_STRING_H

/* BPF lowers constant-size memory intrinsics but not dynamic-size ones.
 * The memory barriers keep LLVM from folding each chunk loop back into a
 * dynamic intrinsic. The tail uses volatile byte accesses for the same reason. */
#define __HAVE_ARCH_MEMCPY 1
#define __HAVE_ARCH_MEMSET 1

static __always_inline void *memcpy(void *dst, const void *src,
				    __kernel_size_t n)
{
	unsigned char *d = dst;
	const unsigned char *s = src;

	while (n >= 8) {
		__builtin_memcpy(d, s, 8);
		asm volatile("" ::: "memory");
		d += 8;
		s += 8;
		n -= 8;
	}
	while (n--) {
		*(volatile unsigned char *)d++ =
			*(const volatile unsigned char *)s++;
	}
	return dst;
}

static __always_inline void *memset(void *dst, int value, __kernel_size_t n)
{
	unsigned char *d = dst;

	while (n >= 8) {
		__builtin_memset(d, value, 8);
		asm volatile("" ::: "memory");
		d += 8;
		n -= 8;
	}
	while (n--) {
		*(volatile unsigned char *)d++ = (unsigned char)value;
	}
	return dst;
}

/* The componentizer selects these after moving owned objects into address
 * space 1. Cross-boundary payloads use small kernel-stack staging buffers. */
#define __ebpfos_arena __attribute__((address_space(1)))

static __always_inline void __ebpfos_arena *
ebpfos_arena_copy_in(void __ebpfos_arena *dst, const void *src,
			     __kernel_size_t n)
{
	unsigned char __ebpfos_arena *d = dst;
	const unsigned char *s = src;

	while (n >= 8) {
		__builtin_memcpy(d, s, 8);
		asm volatile("" ::: "memory");
		d += 8;
		s += 8;
		n -= 8;
	}
	while (n--)
		*(volatile unsigned char __ebpfos_arena *)d++ =
			*(const volatile unsigned char *)s++;
	return dst;
}

static __always_inline void *
ebpfos_arena_copy_out(void *dst, const void __ebpfos_arena *src,
			      __kernel_size_t n)
{
	unsigned char *d = dst;
	const unsigned char __ebpfos_arena *s = src;

	while (n >= 8) {
		__builtin_memcpy(d, s, 8);
		asm volatile("" ::: "memory");
		d += 8;
		s += 8;
		n -= 8;
	}
	while (n--)
		*(volatile unsigned char *)d++ =
			*(const volatile unsigned char __ebpfos_arena *)s++;
	return dst;
}

static __always_inline void __ebpfos_arena *
ebpfos_arena_memset(void __ebpfos_arena *dst, int value,
		     __kernel_size_t n)
{
	unsigned char __ebpfos_arena *d = dst;

	while (n >= 8) {
		__builtin_memset(d, value, 8);
		asm volatile("" ::: "memory");
		d += 8;
		n -= 8;
	}
	while (n--)
		*(volatile unsigned char __ebpfos_arena *)d++ =
			(unsigned char)value;
	return dst;
}

#endif
