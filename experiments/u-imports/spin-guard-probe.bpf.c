// SPDX-License-Identifier: GPL-2.0-only
// Admission-only diagnostics. These are NOT compiled cohort functions.
#include <linux/types.h>
#include <linux/bpf.h>
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))

// No task fields are accessed. A complete name is needed for ksym matching.
struct task_struct {};
struct ebpfos_plain_spin_guard { unsigned char opaque[4]; };
extern struct ebpfos_plain_spin_guard *
bpf_ebpfos_plain_spin_take_task_struct_1632(struct task_struct *owner) __ksym;
extern void bpf_ebpfos_plain_spin_drop(struct ebpfos_plain_spin_guard *guard) __ksym;

#ifndef PROBE
#define PROBE 0
#endif

SEC("fentry/ptrace_may_access")
int ebpfos_program(__u64 *ctx)
{
    // Use an upstream trusted-pointer source for the protocol diagnostic.
    // Real cohort arguments are tested separately, without this substitution.
    struct task_struct *(*current_task)(void) = (void *)BPF_FUNC_get_current_task_btf;
    struct task_struct *task = current_task();
    struct ebpfos_plain_spin_guard *guard =
        bpf_ebpfos_plain_spin_take_task_struct_1632(task);
#if PROBE == 1
    // Missing release: the acquired reference must escape no exit.
    return 0;
#elif PROBE == 2
    bpf_ebpfos_plain_spin_drop(guard);
    bpf_ebpfos_plain_spin_drop(guard);
#elif PROBE == 3
    // A trusted native task pointer does not become a guard through a cast.
    bpf_ebpfos_plain_spin_drop((void *)task);
    bpf_ebpfos_plain_spin_drop(guard);
#elif PROBE == 4
    bpf_ebpfos_plain_spin_drop(guard);
    return *(volatile unsigned char *)guard;
#else
    bpf_ebpfos_plain_spin_drop(guard);
#endif
    return 0;
}

char LICENSE[] SEC("license") = "GPL";
