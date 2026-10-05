// SPDX-License-Identifier: GPL-2.0-only
// Scope-placement control, not a Linux source body or BusyBox provider.
#define SEC(x) __attribute__((section(x), used))
extern void bpf_preempt_disable(void) __attribute__((section(".ksyms")));
extern void bpf_preempt_enable(void) __attribute__((section(".ksyms")));
extern void bpf_rcu_read_lock(void) __attribute__((section(".ksyms")));
extern void bpf_rcu_read_unlock(void) __attribute__((section(".ksyms")));
volatile unsigned long lk_scope_marker;

__attribute__((noinline)) void lk_scope_open(unsigned long value)
{
    if (value & 1) {
        bpf_preempt_disable();
        lk_scope_marker = value;
    } else {
        lk_scope_marker = value;
        bpf_preempt_disable();
    }
}
__attribute__((noinline)) int lk_scope_use(unsigned long value)
{
    lk_scope_open(value);
    unsigned long answer = value + 1;
    bpf_preempt_enable();
    return answer;
}
SEC("syscall") int lk_scope_entry(void *ctx) { return lk_scope_use(42); }
SEC("syscall") int lk_scope_unbalanced(void *ctx) { lk_scope_open(42); return 0; }

__attribute__((noinline)) void lk_rcu_open(unsigned long value)
{
    if (value & 1) {
        bpf_rcu_read_lock();
        lk_scope_marker = value;
    } else {
        lk_scope_marker = value;
        bpf_rcu_read_lock();
    }
}
__attribute__((noinline)) int lk_rcu_use(unsigned long value)
{
    lk_rcu_open(value);
    unsigned long answer = value + 2;
    bpf_rcu_read_unlock();
    return answer;
}
SEC("syscall") int lk_rcu_entry(void *ctx) { return lk_rcu_use(42); }
char lk_license[] SEC("license") = "GPL";
