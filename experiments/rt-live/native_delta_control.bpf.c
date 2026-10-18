// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern int ksys_ftruncate(unsigned int fd, long length, int small) __ksym;
SEC("syscall") int delta_control(void *context)
{
 return ksys_ftruncate((unsigned int)-1, 4096, 0);
}
char LICENSE[] SEC("license") = "GPL";
