// SPDX-License-Identifier: GPL-2.0-only
/* Bind a retained one-argument reader to its real TCP callback slot. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>

struct sock;
struct tcp_congestion_ops {
	__u32 (*SLOT)(struct sock *);
};

extern __u32 READER(struct sock *);

SEC("struct_ops")
__u32 BPF_PROG(read_socket, struct sock *sk)
{
	return READER(sk);
}

SEC(".struct_ops")
struct tcp_congestion_ops reader_ops = {
	.SLOT = (void *)read_socket,
};

char LICENSE[] SEC("license") = "GPL";
