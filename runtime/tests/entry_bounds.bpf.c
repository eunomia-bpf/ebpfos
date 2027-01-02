// SPDX-License-Identifier: GPL-2.0-only OR MIT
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

#if defined(CUBIC) || defined(RENO)
#ifdef RENO
#define GROW tcp_reno_cong_avoid
#define REDUCE tcp_reno_ssthresh
#else
#define GROW cubictcp_cong_avoid
#define REDUCE cubictcp_recalc_ssthresh
#endif
extern void GROW(struct sock *, __u32, __u32);
extern __u32 REDUCE(struct sock *);
extern __u32 tcp_reno_undo_cwnd(struct sock *);

struct tcp_congestion_ops {
#ifdef CUBIC
	void (*init)(struct sock *);
	void (*pkts_acked)(struct sock *, const struct ack_sample *);
	void (*set_state)(struct sock *, __u8);
	void (*cwnd_event_tx_start)(struct sock *);
#endif
	__u32 (*ssthresh)(struct sock *);
	__u32 (*undo_cwnd)(struct sock *);
	void (*cong_avoid)(struct sock *, __u32, __u32);
	char name[16];
};

#ifdef CUBIC
extern void cubictcp_acked(struct sock *, const struct ack_sample *);
extern void cubictcp_init(struct sock *);
extern void cubictcp_state(struct sock *, __u8);
extern void cubictcp_cwnd_event_tx_start(struct sock *);

SEC("struct_ops")
void BPF_PROG(initialize, struct sock *sk) { cubictcp_init(sk); }

SEC("struct_ops")
void BPF_PROG(state, struct sock *sk, __u8 next) { cubictcp_state(sk, next); }

SEC("struct_ops")
void BPF_PROG(acknowledge, struct sock *sk, const struct ack_sample *sample)
{
	cubictcp_acked(sk, sample);
}

SEC("struct_ops")
void BPF_PROG(tx_start, struct sock *sk) { cubictcp_cwnd_event_tx_start(sk); }
#endif

SEC("struct_ops")
__u32 BPF_PROG(threshold, struct sock *sk) { return REDUCE(sk); }

SEC("struct_ops")
__u32 BPF_PROG(undo, struct sock *sk) { return tcp_reno_undo_cwnd(sk); }

SEC("struct_ops")
void BPF_PROG(grow_window, struct sock *sk, __u32 ack, __u32 acked)
{
	GROW(sk, ack, acked);
}

SEC(".struct_ops")
struct tcp_congestion_ops field_ops = {
#ifdef CUBIC
	.init = (void *)initialize,
	.pkts_acked = (void *)acknowledge,
	.set_state = (void *)state,
	.cwnd_event_tx_start = (void *)tx_start,
#endif
	.ssthresh = (void *)threshold,
	.undo_cwnd = (void *)undo,
	.cong_avoid = (void *)grow_window,
	.name = "field_test",
};
#else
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

#endif

char LICENSE[] SEC("license") = "GPL";
