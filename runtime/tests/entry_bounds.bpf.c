// SPDX-License-Identifier: GPL-2.0-only
/* The TCP subsystem promotes only the socket argument to tcp_sock. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>

struct sock;
struct tcp_sock {
	__u32 snd_cwnd;
} __attribute__((preserve_access_index));

struct ack_sample {
	__u32 pkts_acked;
	__s32 rtt_us;
	__u32 in_flight;
};

struct wrapper {
	__u32 prefix;
	struct ack_sample sample;
	__u32 suffix;
};

struct tcp_congestion_ops {
	void (*init)(struct sock *);
	void (*pkts_acked)(struct sock *, const struct ack_sample *);
};

/* A second program must still reach its own entry contract after init. */
SEC("struct_ops")
void BPF_PROG(entry_init, struct sock *sk)
{
}

SEC("struct_ops")
void BPF_PROG(entry_bounds, struct sock *sk, const struct ack_sample *sample)
{
#if defined(TCP)
	__u32 value = ((struct tcp_sock *)sk)->snd_cwnd;
#elif defined(INTERIOR) || defined(PREVIOUS)
	const __u32 *member = &sample->in_flight;

	asm volatile("" : "+r"(member));
	const struct ack_sample *base = container_of(member, struct ack_sample, in_flight);
#ifdef PREVIOUS
	/* Same displacement as BEFORE, starting at the last member. */
	__s32 value = base->rtt_us;
#else
	__u32 value = base->pkts_acked;
#endif
#elif defined(BEFORE)
	__u32 value = container_of(sample, struct wrapper, sample)->prefix;
#elif defined(AFTER)
	__u32 value = container_of(sample, struct wrapper, sample)->suffix;
#elif defined(CROSS)
	__u64 value;

	/* Keep this one wide access even when the C type has 4-byte alignment. */
	asm volatile("%0 = *(u64 *)(%1 + 8)" : "=r"(value) : "r"(sample));
#else
	__u32 value = sample->in_flight;
#endif
	asm volatile("" : : "r"(value));
}

SEC(".struct_ops")
struct tcp_congestion_ops bounds_ops = {
	.init = (void *)entry_init,
	.pkts_acked = (void *)entry_bounds,
};

char LICENSE[] SEC("license") = "GPL";
