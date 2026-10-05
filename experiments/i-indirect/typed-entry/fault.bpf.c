// SPDX-License-Identifier: GPL-2.0-only
/* Synthetic fault fixture, not a rewritten kernel implementation. */
typedef unsigned long long u64;
typedef unsigned int u32;
extern void bpf_ebpfos_component_fault(int error) __attribute__((section(".ksyms")));
__attribute__((noinline)) u32 ebpfos_function_entry(u64 periods, u32 d1, u32 d3)
{
    bpf_ebpfos_component_fault(-14);
    /* Keep all argument loads observable in the stock global-call proof.
     * The native caller must ignore this value when separate status faults.
     */
    return (u32)(periods + d1 + d3);
}
__attribute__((section("fentry/__accumulate_pelt_segments")))
int ebpfos_program(u64 *ctx)
{
    ebpfos_function_entry(ctx[0], ctx[1], ctx[2]);
    return 0;
}
char fixture_license[] __attribute__((section("license"))) = "GPL";
