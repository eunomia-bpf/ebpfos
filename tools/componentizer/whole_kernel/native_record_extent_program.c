// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern unsigned long record_extent(unsigned long);
SEC("syscall") int native_record_extent(unsigned long *context)
{
 context[22]=record_extent(context[0]);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
