// SPDX-License-Identifier: GPL-2.0-only
// These field writers are load-only tests, never attached or executed.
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
} __attribute__((preserve_access_index));

struct tcp_congestion_ops {
	void (*cong_avoid)(struct sock *, __u32, __u32);
};

SEC("struct_ops")
void BPF_PROG(entry, struct sock *sk, __u32 ack, __u32 acked)
{
	volatile struct tcp_sock *tp = (void *)sk;

	/* Even a store of the previous value needs a field grant. */
#if CASE == 6 || CASE == 8
	tp->snd_cwnd = tp->snd_cwnd;
#endif
#if CASE == 7 || CASE == 8
	tp->snd_cwnd_cnt = tp->snd_cwnd_cnt;
#endif
}

SEC(".struct_ops")
struct tcp_congestion_ops field_ops = {
	.cong_avoid = (void *)entry,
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
