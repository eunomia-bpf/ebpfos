// SPDX-License-Identifier: GPL-2.0
/* ABI adapter; dummy_xmit itself comes from unchanged drivers/net/dummy.c. */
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

extern int dummy_xmit(void *skb_handle, void *dev_handle);
extern int dummy_change_carrier(void *dev_handle, _Bool new_carrier);
extern void dummy_get_stats64(void *dev_handle, void *stats_handle);
extern void set_multicast_list(void *dev_handle, void *uc, void *mc);
extern int bpf_ebpfos_effect_net_validate_addr(u64 handle) __ksym;
extern int bpf_ebpfos_effect_net_set_mac_addr(u64 handle) __ksym;

SEC("syscall/ebpfos_component_call")
int dummy_source_provider(struct net_frame *frame)
{
	void *handle;

	if (frame->version != 1 || !frame->object_id)
		return 22;
	handle = (void *)(unsigned long)frame->object_id;
	switch (frame->method_id) {
	case 1:
		if (frame->input_size != sizeof(u64)) return 22;
		frame->status = dummy_xmit(handle, handle);
		break;
	case 2:
		if (frame->input_size) return 22;
		frame->status = bpf_ebpfos_effect_net_validate_addr(
			frame->object_id);
		break;
	case 3:
		if (frame->input_size) return 22;
		set_multicast_list(handle, 0, 0);
		frame->status = 0;
		break;
	case 4:
		if (frame->input_size != 16) return 22;
		frame->status = bpf_ebpfos_effect_net_set_mac_addr(
			frame->object_id);
		break;
	case 5:
		if (frame->input_size) return 22;
		dummy_get_stats64(handle, 0);
		frame->status = 0;
		break;
	case 6:
		if (frame->input_size != 1 || frame->input[0] > 1) return 22;
		frame->status = dummy_change_carrier(handle,
			frame->input[0]);
		break;
	default:
		return 95;
	}
	frame->output_size = 0;
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
