// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern unsigned long flexible_read(unsigned long);
SEC("syscall") int flexible_storage(unsigned long *context)
{
 context[22] = flexible_read(context[0]);
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
