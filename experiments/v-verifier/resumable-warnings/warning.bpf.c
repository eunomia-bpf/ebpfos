// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>

struct bpf_dummy_ops_state;
struct bpf_dummy_ops {
	int (*test_1)(struct bpf_dummy_ops_state *);
};

extern void bpf_ebpfos_warn_once(__u32 site) __ksym;

SEC("struct_ops")
int BPF_PROG(probe_warning, struct bpf_dummy_ops_state *state)
{
#ifdef DYNAMIC
	bpf_ebpfos_warn_once(bpf_get_prandom_u32());
#else
	bpf_ebpfos_warn_once(SITE);
#endif
	return 73;
}

SEC(".struct_ops")
struct bpf_dummy_ops warning_ops = {
	.test_1 = (void *)probe_warning,
};
char LICENSE[] SEC("license") = "GPL";
