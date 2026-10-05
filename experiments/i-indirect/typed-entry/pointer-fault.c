// SPDX-License-Identifier: GPL-2.0-only
// Synthetic fault-before-effects fixture; excluded from the BusyBox metric.
struct s_native_object { unsigned long long value; };
extern void bpf_ebpfos_component_fault(int) __attribute__((section(".ksyms")));
__attribute__((noinline)) struct s_native_object *s_slot_pointer_return_body(struct s_native_object *object,int choose)
{
    bpf_ebpfos_component_fault(-5);
    bpf_ebpfos_component_fault(-22);
    return choose ? object : (void *)0;
}
