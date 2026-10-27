// SPDX-License-Identifier: GPL-2.0
/* ELF relocation fixture: an unresolved import must prevent image creation. */
#define SEC(name) __attribute__((section(name), used))
extern int missing_provider(void *input) __attribute__((section(".ksyms")));
SEC("syscall/ebpfos_dispatch_caller") int caller(void *input)
{
    return missing_provider(input);
}
char LICENSE[] SEC("license") = "GPL";
