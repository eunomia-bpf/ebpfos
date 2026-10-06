// SPDX-License-Identifier: GPL-2.0-only
/* Negative native ABI probes; not product entry generation. */
#ifdef S_BAD_RESULT_PAIR
struct bpf_prog_aux {};
extern void bpf_ebpfos_component_result_pair(unsigned long long, unsigned long long,
    struct bpf_prog_aux *) __attribute__((section(".ksyms")));
#endif
__attribute__((section(S_BAD_RETURN_SECTION), used))
int rejected_native_result(void *context)
{
#ifdef S_BAD_RESULT_PAIR
    bpf_ebpfos_component_result_pair(1, 2, (void *)0);
#endif
    return 0;
}
__attribute__((section("license"), used)) char result_license[] = "GPL";
