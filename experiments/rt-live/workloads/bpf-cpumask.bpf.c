// SPDX-License-Identifier: GPL-2.0-only
// Public BPF API workload: allocate, mutate, observe and release real masks.
#ifndef EBPFOS_BTF_TYPES
#error Compile with the matching image's BTF C declarations.
#endif
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct bpf_cpumask;
struct cpumask;
extern struct bpf_cpumask *bpf_cpumask_create(void) __ksym;
extern void bpf_cpumask_release(struct bpf_cpumask *) __ksym;
extern void bpf_cpumask_set_cpu(__u32, struct bpf_cpumask *) __ksym;
extern void bpf_cpumask_clear_cpu(__u32, struct bpf_cpumask *) __ksym;
extern _Bool bpf_cpumask_test_cpu(__u32, const struct cpumask *) __ksym;
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;
SEC("syscall") int cpumask_operations(void *ctx)
{
    struct bpf_cpumask *mask = bpf_cpumask_create();
    unsigned errors = 0;
    if (!mask) return 1;
    bpf_rcu_read_lock();
    if (bpf_cpumask_test_cpu(0, (const struct cpumask *)mask)) ++errors;
#pragma clang loop unroll(disable)
    for (unsigned i = 0; i < 16; ++i) {
        bpf_cpumask_set_cpu(0, mask);
        if (!bpf_cpumask_test_cpu(0, (const struct cpumask *)mask)) ++errors;
        bpf_cpumask_clear_cpu(0, mask);
        if (bpf_cpumask_test_cpu(0, (const struct cpumask *)mask)) ++errors;
    }
    bpf_cpumask_set_cpu(~0U, mask);
    bpf_cpumask_clear_cpu(~0U, mask);
    if (bpf_cpumask_test_cpu(0, (const struct cpumask *)mask)) ++errors;
    bpf_rcu_read_unlock();
    bpf_cpumask_release(mask);
    return errors ? 2 : 0;
}
char _license[] SEC("license") = "GPL";
