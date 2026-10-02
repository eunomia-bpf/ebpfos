// SPDX-License-Identifier: MIT
/* Diagnostic provider: report a block I/O error after entering the route. */
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;
typedef unsigned long long u64;

struct frame {
	u32 version, flags;
	u64 method_id, object_id, epoch;
	u32 input_size, output_capacity;
	unsigned char input[128];
	int status;
	u32 output_size;
	unsigned char output[128];
};

SEC("syscall/ebpfos_component_call")
int postentry_fault(struct frame *frame)
{
	frame->status = 10; /* BLK_STS_IOERR */
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
