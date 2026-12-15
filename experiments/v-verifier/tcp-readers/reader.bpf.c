// SPDX-License-Identifier: GPL-2.0-only
/* Bind retained functions to their real TCP callback slots. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>

struct sock;
struct ack_sample;
#ifdef SECOND
#define INPUTS struct sock *sk, SECOND arg
#define ARGS sk, arg
#else
#define INPUTS struct sock *sk
#define ARGS sk
#endif

struct tcp_congestion_ops {
	RESULT (*SLOT)(INPUTS);
#ifdef RECOVERY
	__u32 (*undo_cwnd)(struct sock *);
	void (*cong_avoid)(struct sock *, __u32, __u32);
	char name[16];
#endif
};

extern RESULT READER(INPUTS);

SEC("struct_ops")
RESULT BPF_PROG(read_socket, INPUTS)
{
	return READER(ARGS);
}

#ifdef RECOVERY
extern __u32 tcp_reno_undo_cwnd(struct sock *);

SEC("struct_ops")
__u32 BPF_PROG(undo_window, struct sock *sk)
{
	return tcp_reno_undo_cwnd(sk);
}

extern void tcp_reno_cong_avoid(struct sock *, __u32, __u32);

SEC("struct_ops")
void BPF_PROG(grow_window, struct sock *sk, __u32 ack, __u32 acked)
{
	tcp_reno_cong_avoid(sk, ack, acked);
}

/* TCP requires this slot even for the control without window growth. */
SEC("struct_ops")
void BPF_PROG(hold_window, struct sock *sk, __u32 ack, __u32 acked)
{
}

SEC(".struct_ops")
struct tcp_congestion_ops control_ops = {
	.ssthresh = (void *)read_socket,
	.undo_cwnd = (void *)undo_window,
	.cong_avoid = (void *)hold_window,
	.name = "reader_test",
};
#endif

SEC(".struct_ops")
struct tcp_congestion_ops reader_ops = {
	.SLOT = (void *)read_socket,
#ifdef RECOVERY
	.undo_cwnd = (void *)undo_window,
	.cong_avoid = (void *)grow_window,
	.name = "reader_test",
#endif
};

char LICENSE[] SEC("license") = "GPL";
