// SPDX-License-Identifier: GPL-2.0
/* L3 control for the typed peer-forward effect. */
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))
typedef unsigned int u32;
typedef unsigned long long u64;
typedef signed int s32;
struct net_frame {
	u32 version, flags;
	u64 method_id, object_id, epoch;
	u32 input_size, output_capacity;
	unsigned char input[128];
	s32 status;
	u32 output_size;
	unsigned char output[128];
};
extern int bpf_ebpfos_effect_net_peer_forward(u64 handle) __ksym;
extern long long bpf_ebpfos_effect_net_peer_rx_mode(u64 handle) __ksym;
extern int bpf_ebpfos_effect_net_native_xmit(u64 handle) __ksym;

SEC("syscall/ebpfos_component_call")
int veth_provider(struct net_frame *frame)
{
	long long mode;

	if (frame->version != 1 || !frame->object_id ||
	    frame->method_id != 1 || frame->input_size != sizeof(u64))
		return 22;
	mode = bpf_ebpfos_effect_net_peer_rx_mode(frame->object_id);
	frame->status = mode < 0 ? (int)mode : mode ?
		bpf_ebpfos_effect_net_native_xmit(frame->object_id) :
		bpf_ebpfos_effect_net_peer_forward(frame->object_id);
	frame->output_size = 0;
	return 0;
}
char LICENSE[] SEC("license") = "GPL";
