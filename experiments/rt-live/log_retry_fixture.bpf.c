// SPDX-License-Identifier: GPL-2.0-only
/* Admission controls only; these synthetic bodies are never switched in. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

__noinline unsigned long randomize_page(unsigned long start, unsigned long range)
{
#ifdef RT_BAD_MEMORY
 return *(volatile unsigned long *)start;
#else
 return start + range;
#endif
}

SEC("syscall") int log_fixture(void *context)
{
 return randomize_page(1, 2);
}
char LICENSE[] SEC("license") = "GPL";
