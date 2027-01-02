// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Load-only controls. Keep the pointer and its non-adjacent byte count live. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

#define TAG(name) __attribute__((btf_decl_tag("arg:" name)))
#define REQUIRED TAG("nonnull")
#define INPUT REQUIRED TAG("readonly")
#define SPAN TAG("sz:2")
#ifdef WRITABLE
#define ACCESS REQUIRED
#else
#define ACCESS INPUT
#endif
#ifdef FIXED
#define LENGTH
#elif defined(SELF_COUNT)
#define LENGTH TAG("sz:0")
#else
#define LENGTH SPAN
#endif

#ifdef LIMIT
#define BOUND TAG("max:" LIMIT)
#else
#define BOUND
#endif

__noinline int consume(__u64 *data ACCESS LENGTH, __u64 key, __u64 bytes BOUND)
{
	asm volatile("" : : "r"(data), "r"(key), "r"(bytes) : "memory");
	return bytes == key;
}

#ifdef FORWARD
__noinline int relay(__u64 *data INPUT SPAN, __u64 key, __u64 bytes)
{
#ifdef REPLACE_COUNT
	return consume(data, bytes, key & 7);
#else
	return consume(data, key, bytes);
#endif
}
#define CALLEE relay
#else
#define CALLEE consume
#endif

SEC("syscall") int control(void *ctx)
{
	__u64 data = 1;

#ifdef NULL_INPUT
	return CALLEE(0, 1, 0);
#elif defined(SECOND_DATA)
	int first = CALLEE(&data, 1, sizeof(data));

	return first + CALLEE(SECOND_DATA, first, SECOND_BYTES);
#elif defined(OVERSIZED)
	return CALLEE(&data, 1, sizeof(data) + 1);
#else
	return CALLEE(&data, 1, sizeof(data));
#endif
}

char LICENSE[] SEC("license") = "GPL";
