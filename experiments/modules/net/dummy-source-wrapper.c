// SPDX-License-Identifier: GPL-2.0
/* ABI adapter; dummy_xmit itself comes from unchanged drivers/net/dummy.c. */
#define SEC(name) __attribute__((section(name), used))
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

SEC("syscall/ebpfos_component_call")
int dummy_source_provider(struct net_frame *frame)
{
	int result;

	if (frame->version != 1 || frame->method_id != 1 ||
	    frame->input_size != sizeof(u64) || !frame->object_id)
		return 22;
	result = dummy_xmit((void *)(unsigned long)frame->object_id,
			    (void *)(unsigned long)frame->object_id);
	frame->status = 0;
	frame->output_size = 0;
	return result;
}

char LICENSE[] SEC("license") = "GPL";
