// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern unsigned long storage_read(unsigned long, unsigned long);
SEC("syscall") int storage_program(unsigned long *context)
{
 context[22] = storage_read(context[0], context[1]);
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
