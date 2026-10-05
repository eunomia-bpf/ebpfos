// SPDX-License-Identifier: GPL-2.0-only
// Synthetic first-fault fixture, excluded from BusyBox. Match the diagnostic
// image's BTF typedef contract as well as its field layout.
typedef unsigned long long __u64;
typedef __u64 u64;
typedef int __s32;
typedef __s32 s32;
struct s_native_object { u64 value; };
extern void bpf_ebpfos_component_fault(int) __attribute__((section(".ksyms")));
__attribute__((noinline)) struct s_native_object *s_slot_pointer_return_body(struct s_native_object *object, s32 choose)
{
    bpf_ebpfos_component_fault(-5);
    bpf_ebpfos_component_fault(-22);
    return choose ? object : (void *)0;
}
