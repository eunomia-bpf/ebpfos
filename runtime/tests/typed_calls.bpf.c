// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Load-only controls using the running kernel's field and provider types. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

#ifdef PROVIDER
#if defined(READONLY) || defined(READ_SOURCE)
const volatile __u64 data = 1;
#endif
#ifdef READ_SOURCE
extern unsigned long _copy_to_user(void *, const void *, unsigned long) __ksym;

SEC("syscall") int read_source(void *ctx)
{
	typeof(&_copy_to_user) copy = _copy_to_user;

#ifdef INDIRECT
	asm volatile("" : "+r"(copy));
#endif
	/* Only the bytes from the selected start to the end are readable. */
	const char *source = (const char *)&data;
	unsigned long length = sizeof(data);

#ifdef INTERIOR
	source += sizeof(__u32);
	length -= sizeof(__u32);
#endif
#ifdef OVER
	length++;
#endif
	return copy(0, source, length);
}
#else
extern long copy_from_kernel_nofault(void *, const void *, unsigned long) __ksym;

SEC("syscall") int provider_call(void *ctx)
{
	__u64 value = 0;
#ifdef INDIRECT
	typeof(&copy_from_kernel_nofault) copy = copy_from_kernel_nofault;

	asm volatile("" : "+r"(copy));
#else
#define copy copy_from_kernel_nofault
#endif
#ifdef READONLY
	return copy((void *)&data, 0, sizeof(data));
#elif defined(EMPTY)
	return copy(0, 0, 0);
#elif defined(NULL_DATA)
	return copy(0, 0, sizeof(value));
#elif defined(OVER)
	return copy(&value, 0, sizeof(value) + 1);
#else
	return copy(&value, 0, sizeof(value)) ? 0 : (int)value;
#endif
}
#endif
#else
struct restart_block {
	long (*fn)(struct restart_block *);
} __attribute__((preserve_access_index));

struct task_struct {
	struct restart_block restart_block;
} __attribute__((preserve_access_index));

SEC("syscall") int field_call(void *ctx)
{
	struct task_struct *task = bpf_get_current_task_btf();
	struct restart_block *block = &task->restart_block;
	long (*fn)(struct restart_block *) = block->fn;

#ifndef UNGUARDED
	if (!fn)
		return 0;
#endif
#ifdef NULL_DATA
	return fn(0);
#elif defined(WRONG_TYPE)
	return fn((struct restart_block *)task);
#else
	return fn(block);
#endif
}
#endif

char LICENSE[] SEC("license") = "GPL";
