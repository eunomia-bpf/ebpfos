// SPDX-License-Identifier: GPL-2.0-only
// Scope-linking diagnostic, not a Linux source body or BusyBox provider.
#define SEC(x) __attribute__((section(x), used))
extern void bpf_preempt_disable(void) __attribute__((section(".ksyms")));
extern void bpf_preempt_enable(void) __attribute__((section(".ksyms")));
__attribute__((noinline)) void lk_scope_open(void) { bpf_preempt_disable(); }
__attribute__((noinline)) int lk_scope_use(unsigned long value)
{
    lk_scope_open();
    unsigned long answer = value + 1;
    bpf_preempt_enable();
    return answer;
}
SEC("syscall") int lk_scope_entry(void *ctx) { return lk_scope_use(42); }
SEC("syscall") int lk_scope_unbalanced(void *ctx) { lk_scope_open(); return 0; }
char lk_license[] SEC("license") = "GPL";
