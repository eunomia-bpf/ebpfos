// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern const void storage_global __ksym;
SEC("syscall") int storage_address(unsigned long *context)
{
 context[22] = (unsigned long)&storage_global;
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
