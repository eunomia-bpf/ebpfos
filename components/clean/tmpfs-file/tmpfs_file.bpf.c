// SPDX-License-Identifier: GPL-2.0
/* Bounded, verifier-strict regular-file state machine. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "state.h"

#define COPY_MAX 256U
#define ERR_IO 5
#define ERR_FAULT 14
#define ERR_INVAL 22
#define ERR_FBIG 27
#define ERR_PROTO 71

struct tmpfs_frame {
	__u32 version, flags;
	__u64 method_id, object_id, epoch;
	__u32 input_size, output_capacity;
	__u8 input[128];
	__s32 status;
	__u32 output_size;
	__u8 output[128];
};

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, struct ebpfos_tmpfs_state);
} tmpfs_state SEC(".maps");

extern int bpf_ebpfos_effect_lock(__u64 handle) __ksym;
extern int bpf_ebpfos_effect_unlock(__u64 handle) __ksym;
extern long bpf_ebpfos_effect_copy_from_iter(__u64 handle,
					      void *dst, __u32 dst__sz) __ksym;
extern long bpf_ebpfos_effect_copy_to_iter(__u64 handle,
					    const void *src, __u32 src__sz) __ksym;

static __always_inline int state_valid(const struct ebpfos_tmpfs_state *state)
{
	return state->magic == EBPFOS_TMPFS_MAGIC &&
		state->version == EBPFOS_TMPFS_VERSION &&
		state->size <= EBPFOS_TMPFS_CAPACITY;
}

static __always_inline void iter_reply(struct tmpfs_frame *frame,
					      __u64 consumed, __s64 position)
{
	struct ebpfos_tmpfs_iter_result result = {
		.consumed = consumed,
		.position = position,
	};

	__builtin_memcpy(frame->output, &result, sizeof(result));
	frame->output_size = sizeof(result);
}

static __always_inline int run_iter(struct tmpfs_frame *frame, int write)
{
	struct ebpfos_tmpfs_iter_request request;
	struct ebpfos_tmpfs_state *state;
	__u8 buffer[COPY_MAX] = {};
	__u64 position, available, requested, moved = 0;
	__u32 key = 0, amount;
	long copied;

	if (frame->input_size != sizeof(request) ||
	    frame->output_capacity < sizeof(struct ebpfos_tmpfs_iter_result))
		return ERR_INVAL;
	__builtin_memcpy(&request, frame->input, sizeof(request));
	if (request.reserved || request.position < 0) {
		frame->status = -ERR_INVAL;
		iter_reply(frame, 0, request.position);
		return 0;
	}
	position = request.position;
	requested = request.requested;
	state = bpf_map_lookup_elem(&tmpfs_state, &key);
	if (!state)
		return ERR_IO;
	if (bpf_ebpfos_effect_lock(frame->object_id))
		return ERR_IO;
	if (!state_valid(state)) {
		bpf_ebpfos_effect_unlock(frame->object_id);
		return ERR_PROTO;
	}
	frame->status = 0;
	if (write && (request.file_flags & EBPFOS_TMPFS_APPEND))
		position = state->size;
	if (position > EBPFOS_TMPFS_CAPACITY) {
		frame->status = write ? -ERR_FBIG : 0;
		goto done;
	}
	available = write ? EBPFOS_TMPFS_CAPACITY - position :
		position < state->size ? state->size - position : 0;
	if (write && requested && !available)
		frame->status = -ERR_FBIG;
	amount = requested > COPY_MAX ? COPY_MAX : requested;
	if (amount > available)
		amount = available;
	if (!amount)
		goto done;
	if (!write) {
#pragma clang loop unroll(disable)
		for (__u32 i = 0; i < COPY_MAX; ++i) {
			__u32 index = (__u32)position + i;

			if (i >= amount)
				break;
			if (index >= EBPFOS_TMPFS_CAPACITY)
				break;
			/* Keep the checked sum intact for the stock verifier. */
			barrier_var(index);
			buffer[i] = state->bytes[index];
		}
		copied = bpf_ebpfos_effect_copy_to_iter(frame->object_id,
							buffer, amount);
	} else {
		copied = bpf_ebpfos_effect_copy_from_iter(frame->object_id,
							  buffer, amount);
		if (copied > 0) {
#pragma clang loop unroll(disable)
			for (__u32 i = 0; i < COPY_MAX; ++i) {
				__u32 index = (__u32)position + i;

				if (i >= copied)
					break;
				if (index >= EBPFOS_TMPFS_CAPACITY)
					break;
				/* Keep the checked sum intact for the stock verifier. */
				barrier_var(index);
				state->bytes[index] = buffer[i];
			}
			if (position + copied > state->size)
				state->size = position + copied;
		}
	}
	if (copied < 0)
		frame->status = copied;
	else if (!copied)
		frame->status = -ERR_FAULT;
	else {
		position += copied;
		moved = copied;
	}
done:
	bpf_ebpfos_effect_unlock(frame->object_id);
	iter_reply(frame, moved, position);
	return 0;
}

static __always_inline int run_seek(struct tmpfs_frame *frame)
{
	struct ebpfos_tmpfs_seek_request request;
	struct ebpfos_tmpfs_state *state;
	__u32 key = 0;
	__s64 base, position;

	if (frame->input_size != sizeof(request) ||
	    frame->output_capacity < sizeof(position))
		return ERR_INVAL;
	__builtin_memcpy(&request, frame->input, sizeof(request));
	state = bpf_map_lookup_elem(&tmpfs_state, &key);
	if (!state)
		return ERR_IO;
	if (bpf_ebpfos_effect_lock(frame->object_id))
		return ERR_IO;
	if (!state_valid(state)) {
		bpf_ebpfos_effect_unlock(frame->object_id);
		return ERR_PROTO;
	}
	if (request.whence == 0)
		base = 0;
	else if (request.whence == 1)
		base = request.position;
	else if (request.whence == 2)
		base = state->size;
	else {
		frame->status = -ERR_INVAL;
		goto out;
	}
	/* The bounded contract deliberately refuses positions past capacity. */
	if (base < 0 || base > EBPFOS_TMPFS_CAPACITY ||
	    request.offset < -base ||
	    request.offset > EBPFOS_TMPFS_CAPACITY - base) {
		frame->status = -ERR_INVAL;
		goto out;
	}
	position = base + request.offset;
	if (position < 0 || position > EBPFOS_TMPFS_CAPACITY) {
		frame->status = -ERR_INVAL;
		goto out;
	}
	frame->status = 0;
	request.position = position;
out:
	bpf_ebpfos_effect_unlock(frame->object_id);
	__builtin_memcpy(frame->output, &request.position,
			 sizeof(request.position));
	frame->output_size = sizeof(request.position);
	return 0;
}

SEC("syscall/ebpfos_component_call")
int tmpfs_file_provider(struct tmpfs_frame *frame)
{
	if (frame->version != 1 || !frame->object_id || (frame->flags & ~1U))
		return ERR_INVAL;
	if (frame->method_id == EBPFOS_TMPFS_READ_ITER)
		return run_iter(frame, 0);
	if (frame->method_id == EBPFOS_TMPFS_WRITE_ITER)
		return run_iter(frame, 1);
	if (frame->method_id == EBPFOS_TMPFS_LLSEEK)
		return run_seek(frame);
	if (frame->method_id == EBPFOS_TMPFS_FSYNC ||
	    frame->method_id == EBPFOS_TMPFS_RELEASE) {
		frame->status = 0;
		frame->output_size = 0;
		return 0;
	}
	return 95;
}

char LICENSE[] SEC("license") = "GPL";
