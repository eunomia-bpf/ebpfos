// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef STORAGE_ADDRESS_SYMBOL
#define STORAGE_ADDRESS_SYMBOL storage_global
#endif
extern const void STORAGE_ADDRESS_SYMBOL __ksym;
SEC("syscall") int storage_address(unsigned long *context)
{
 context[22] = (unsigned long)&STORAGE_ADDRESS_SYMBOL;
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
