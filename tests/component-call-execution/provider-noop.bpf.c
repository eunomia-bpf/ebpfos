// SPDX-License-Identifier: GPL-2.0
/* A provider that is verifier-admitted, sealed, published and actually entered,
 * and that does nothing: it returns the status the caller expects and writes no
 * output at all. This is the callee-side shape of a `bpf_ktime_get_ns`
 * substitution, and real acceptance must reject it.
 */
#define SEC(name) __attribute__((section(name), used))
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
struct frame {
	u32 version, flags; u64 method_id, object_id, epoch;
	u32 input_size, output_capacity; u8 input[128];
	int status; u32 output_size; u8 output[128];
};

SEC("syscall/ebpfos_component_call")
int component_provider(struct frame *frame)
{
	if (frame->version != 1)
		return 22;
	/* mimics the successful status without producing its effects */
	return 0x2a;
}
char LICENSE[] SEC("license") = "GPL";
