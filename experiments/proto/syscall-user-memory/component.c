// SPDX-License-Identifier: GPL-2.0
#include "abi.h"
#include <bpf/bpf_helpers.h>
#ifdef NONSLEEP
SEC("raw_tp/sys_enter")
#else
SEC("syscall")
#endif
unsigned component(struct entry *context)
{
 __u64 value = 0;
 int status;
#ifdef DIRECT
 value = *(volatile __u64 *)(unsigned long)context->address;
 status = 0;
#elif defined(NOFAULT)
 status = bpf_probe_read_user(&value, sizeof(value),
                              (const void *)(unsigned long)context->address);
#else
 status = bpf_copy_from_user(&value, sizeof(value),
                             (const void *)(unsigned long)context->address);
#endif
#ifdef NONSLEEP
 return status ? 1 : (unsigned)value;
#else
 context->value = value;
 context->status = status;
 context->task = bpf_get_current_pid_tgid();
 return 0;
#endif
}
char component_license[] SEC("license") = "GPL";
