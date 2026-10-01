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
#ifdef M2_VETH_SOURCE
extern int veth_get_iflink(void *dev_handle);
#endif
#ifdef M2_VETH_SOURCE_XMIT
extern int veth_xmit(void *skb_handle, void *dev_handle);
#endif

SEC("syscall/ebpfos_component_call")
int veth_provider(struct net_frame *frame)
{
	long long mode;

	if (frame->version != 1 || !frame->object_id)
		return 22;
#ifdef M2_VETH_SOURCE
	if (frame->method_id == 7) {
		if (frame->input_size) return 22;
		frame->status = veth_get_iflink(
			(void *)(unsigned long)frame->object_id);
		frame->output_size = 0;
		return 0;
	}
#endif
	if (frame->method_id != 1 || frame->input_size != sizeof(u64))
		return 22;
	mode = bpf_ebpfos_effect_net_peer_rx_mode(frame->object_id);
#ifdef M2_VETH_SOURCE_XMIT
	if (mode == 0) {
		int result = veth_xmit((void *)(unsigned long)frame->object_id,
				       (void *)(unsigned long)frame->object_id);
		frame->status = result == 0 || result == 1 ? 0 : result;
	} else
#endif
		frame->status = mode < 0 ? (int)mode : mode ?
			bpf_ebpfos_effect_net_native_xmit(frame->object_id) :
			bpf_ebpfos_effect_net_peer_forward(frame->object_id);
	frame->output_size = 0;
	return 0;
}
char LICENSE[] SEC("license") = "GPL";
