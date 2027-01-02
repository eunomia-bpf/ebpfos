// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Only the bounded TCP pair runs, on guest loopback with both grants.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

#ifndef CASE
#define CASE 0
#endif

#if CASE >= 6
#include <bpf/bpf_tracing.h>

struct sock;
struct tcp_sock {
	__u32 snd_cwnd;
	__u32 snd_cwnd_cnt;
	__u32 snd_cwnd_clamp;
} __attribute__((preserve_access_index));

struct tcp_congestion_ops {
	void (*cong_avoid)(struct sock *, __u32, __u32);
	__u32 (*ssthresh)(struct sock *);
	__u32 (*undo_cwnd)(struct sock *);
	char name[16];
};

SEC("struct_ops")
void BPF_PROG(entry, struct sock *sk, __u32 ack, __u32 acked)
{
	volatile struct tcp_sock *tp = (void *)sk;

	/* The single-field controls store the previous value. */
#if CASE == 6
	tp->snd_cwnd = tp->snd_cwnd;
#elif CASE == 7
	tp->snd_cwnd_cnt = tp->snd_cwnd_cnt;
#else
	/* At most two increments on each fresh connection. */
	__u32 window = tp->snd_cwnd, count = tp->snd_cwnd_cnt;

	if (acked && count < 2 && window && window < tp->snd_cwnd_clamp) {
		tp->snd_cwnd = window + 1;
		tp->snd_cwnd_cnt = count + 1;
	}
#endif
}

#if CASE == 8
SEC("struct_ops")
__u32 BPF_PROG(threshold, struct sock *sk)
{
	__u32 half = ((struct tcp_sock *)sk)->snd_cwnd / 2;

	return half < 2 ? 2 : half;
}

SEC("struct_ops")
__u32 BPF_PROG(undo, struct sock *sk)
{
	return ((struct tcp_sock *)sk)->snd_cwnd;
}
#endif

SEC(".struct_ops")
struct tcp_congestion_ops field_ops = {
	.cong_avoid = (void *)entry,
#if CASE == 8
	.ssthresh = (void *)threshold,
	.undo_cwnd = (void *)undo,
	.name = "field_test",
#endif
};
#else
struct task_struct {
	unsigned flags;
	int pid;
	struct task_struct *real_parent;
} __attribute__((preserve_access_index));

#if CASE == 5
__attribute__((noinline)) static int writer(struct task_struct *task)
{
	task->pid = 0;
	return 0;
}
#endif

SEC("raw_tp/sys_enter") int entry(void *context)
{
	struct task_struct *task = bpf_get_current_task_btf();
#if CASE == 0
	task->flags = 0;
#elif CASE == 1
	task->pid = 0;
#elif CASE == 2
	task->real_parent = task;
#elif CASE == 3
	task->real_parent = (void *)1;
#elif CASE == 4
	*(unsigned *)&task->real_parent = 0;
#elif CASE == 5
	return writer(task);
#endif
	return 0;
}
#endif
char LICENSE[] SEC("license") = "GPL";
