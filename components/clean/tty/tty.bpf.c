// SPDX-License-Identifier: GPL-2.0
/* Synchronous console-tty write provider for the canonical component frame. */
#include <linux/bpf.h>
#include "../../include/ebpfos_bpf.h"

#define __ksym __attribute__((section(".ksyms")))

#define WRITE_ITER 2U
#define NONBLOCK 1U
#ifdef EBPFOS_TTY_V2
#define TTY_CHUNK 256U
#else
#define TTY_CHUNK 128U
#endif

extern long bpf_ebpfos_effect_copy_from_iter(__u64 handle, void *dst,
					      __u32 dst__sz) __ksym;
/* The sole terminal effect: emit via the bound tty's driver, never tty_write. */
extern long bpf_ebpfos_effect_tty_emit(__u64 handle, const void *src,
					       __u32 src__sz, __u32 flags) __ksym;
extern int bpf_ebpfos_effect_iter_revert(__u64 handle, __u32 count) __ksym;

SEC("syscall/ebpfos_component_call")
int tty_provider(struct ebpfos_component_call_frame *frame)
{
	__u8 bytes[TTY_CHUNK] = {};
	__u64 requested, moved = 0;
	long copied, emitted;
	__u32 amount;
	int error = 0;

	if (frame->version != EBPFOS_COMPONENT_CALL_ABI_VERSION ||
	    frame->method_id != WRITE_ITER || !frame->object_id ||
	    frame->input_size != sizeof(requested) ||
	    frame->output_capacity < sizeof(moved) ||
	    (frame->flags & ~NONBLOCK))
		return 22;
	__builtin_memcpy(&requested, frame->input, sizeof(requested));
	frame->status = 0;
	frame->output_size = sizeof(moved);
	if (!requested)
		goto out;

	/* A short successful write is legal; the route validates iterator delta. */
	amount = requested > TTY_CHUNK ? TTY_CHUNK : requested;
	copied = bpf_ebpfos_effect_copy_from_iter(frame->object_id, bytes,
						     amount);
	if (copied < 0) {
		error = copied;
		goto out;
	}
	if (copied != amount) {
		if (copied > 0 && bpf_ebpfos_effect_iter_revert(
				frame->object_id, copied))
			return 71;
		error = -14; /* EFAULT: a tty write does not emit a partial copy. */
		goto out;
	}
	emitted = bpf_ebpfos_effect_tty_emit(frame->object_id, bytes, amount,
						 frame->flags & NONBLOCK);
	if (emitted > amount)
		return 71;
	if (emitted < 0)
		error = emitted;
	else
		moved = emitted;
	if (moved < (__u64)copied && bpf_ebpfos_effect_iter_revert(
				frame->object_id, (__u32)copied - moved))
		return 71;
	if (!moved && !error)
		error = -11; /* A zero-byte nonempty write made no progress. */
out:
	frame->status = error;
	__builtin_memcpy(frame->output, &moved, sizeof(moved));
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
