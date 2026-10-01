// SPDX-License-Identifier: GPL-2.0
/* Netdev route provider used to establish the L1/verifier/KVM control path. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

struct net_frame {
	__u32 version, flags;
	__u64 method_id, object_id, epoch;
	__u32 input_size, output_capacity;
	__u8 input[128];
	__s32 status;
	__u32 output_size;
	__u8 output[128];
};

extern long bpf_ebpfos_effect_net_skb_len(__u64 handle) __ksym;
extern int bpf_ebpfos_effect_net_tx_complete(__u64 handle) __ksym;

SEC("syscall/ebpfos_component_call")
int dummy_net_provider(struct net_frame *frame)
{
	__u64 expected;
	long length;

	if (frame->version != 1 || frame->method_id != 1 ||
	    frame->input_size != sizeof(expected) || !frame->object_id)
		return 22;
	__builtin_memcpy(&expected, frame->input, sizeof(expected));
	length = bpf_ebpfos_effect_net_skb_len(frame->object_id);
	if (length < 0 || expected != (__u64)length)
		return 71;
	if (bpf_ebpfos_effect_net_tx_complete(frame->object_id))
		return 5;
	frame->status = 0;
	frame->output_size = 0;
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
