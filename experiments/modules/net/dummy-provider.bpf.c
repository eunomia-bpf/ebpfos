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
extern int bpf_ebpfos_effect_net_validate_addr(__u64 handle) __ksym;
extern int bpf_ebpfos_effect_net_set_mac_addr(__u64 handle) __ksym;
extern int bpf_ebpfos_effect_net_lstats_read(__u64 handle) __ksym;
extern int bpf_ebpfos_effect_net_carrier_set(__u64 handle, __u32 up) __ksym;

SEC("syscall/ebpfos_component_call")
int dummy_net_provider(struct net_frame *frame)
{
	__u64 expected;
	long length;

	if (frame->version != 1 || !frame->object_id)
		return 22;
	switch (frame->method_id) {
	case 1:
		if (frame->input_size != sizeof(expected)) return 22;
		__builtin_memcpy(&expected, frame->input, sizeof(expected));
		length = bpf_ebpfos_effect_net_skb_len(frame->object_id);
		if (length < 0 || expected != (__u64)length)
			return 71;
		if (bpf_ebpfos_effect_net_tx_complete(frame->object_id))
			return 5;
		frame->status = 0;
		break;
	case 2:
		if (frame->input_size) return 22;
		frame->status = bpf_ebpfos_effect_net_validate_addr(frame->object_id);
		break;
	case 3:
		if (frame->input_size) return 22;
		frame->status = 0;
		break;
	case 4:
		if (frame->input_size != 16) return 22;
		frame->status = bpf_ebpfos_effect_net_set_mac_addr(frame->object_id);
		break;
	case 5:
		if (frame->input_size) return 22;
		frame->status = bpf_ebpfos_effect_net_lstats_read(frame->object_id);
		break;
	case 6:
		if (frame->input_size != 1 || frame->input[0] > 1) return 22;
		frame->status = bpf_ebpfos_effect_net_carrier_set(frame->object_id,
			frame->input[0]);
		break;
	default:
		return 95;
	}
	frame->output_size = 0;
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
