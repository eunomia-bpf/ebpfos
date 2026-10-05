// SPDX-License-Identifier: GPL-2.0-only
// Synthetic diagnostic fault before effects, not a kernel implementation.
struct s_native_pair { unsigned long long a,b; };
extern void bpf_ebpfos_component_fault(int) __attribute__((section(".ksyms")));
__attribute__((noinline)) unsigned long long s_slot_aggregate_body(unsigned long long a,
    unsigned long long b,unsigned long long c,unsigned long long d,unsigned long long e,
    struct s_native_pair pair,unsigned long long f)
{
    bpf_ebpfos_component_fault(-5);
    bpf_ebpfos_component_fault(-22);
    return a+b+c+d+e+pair.a+pair.b+f;
}
