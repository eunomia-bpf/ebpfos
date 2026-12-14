// SPDX-License-Identifier: GPL-2.0-only
/* Bind a retained one-argument function to its real TCP callback slot. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>

struct sock;
struct tcp_congestion_ops {
	RESULT (*SLOT)(struct sock *);
};

extern RESULT READER(struct sock *);

SEC("struct_ops")
RESULT BPF_PROG(read_socket, struct sock *sk)
{
	return READER(sk);
}

SEC(".struct_ops")
struct tcp_congestion_ops reader_ops = {
	.SLOT = (void *)read_socket,
};

char LICENSE[] SEC("license") = "GPL";
