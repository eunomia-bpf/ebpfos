// SPDX-License-Identifier: GPL-2.0
/* Verifier-strict pipe state machine for the canonical component-call frame. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "state.h"

#define READ_ITER 1U
#define WRITE_ITER 2U
#define POLL 3U
#define RELEASE 4U
#define READ_SLOT 0U
#define WRITE_SLOT 1U
#define COPY_MAX 256U
#define NONBLOCK 1U

struct pipe_frame {
	__u32 version, flags;
	__u64 method_id, object_id, epoch;
	__u32 input_size, output_capacity;
	__u8 input[128];
	__s32 status;
	__u32 output_size;
	__u8 output[128];
};

#ifdef EBPFOS_PIPE_LAYOUT_V2
typedef struct ebpfos_pipe_v2_state pipe_state_t;
#define PIPE_MAGIC EBPFOS_PIPE_V2_MAGIC
#else
typedef struct ebpfos_pipe_v1_state pipe_state_t;
#define PIPE_MAGIC EBPFOS_PIPE_V1_MAGIC
#endif

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, pipe_state_t);
} pipe_state SEC(".maps");

extern int bpf_ebpfos_effect_lock(__u64 handle) __ksym;
extern int bpf_ebpfos_effect_unlock(__u64 handle) __ksym;
extern long bpf_ebpfos_effect_sequence(__u64 handle, __u32 slot) __ksym;
extern int bpf_ebpfos_effect_wait(__u64 handle, __u32 slot, __u64 seen) __ksym;
extern int bpf_ebpfos_effect_wake(__u64 handle, __u32 slot, __u32 mask) __ksym;
extern long bpf_ebpfos_effect_copy_from_iter(__u64 handle,
					      void *dst, __u32 dst__sz) __ksym;
extern long bpf_ebpfos_effect_copy_to_iter(__u64 handle,
					    const void *src, __u32 src__sz) __ksym;
extern int bpf_ebpfos_effect_poll(__u64 handle, __u32 slot) __ksym;

static __always_inline __u64 state_head(const pipe_state_t *state)
{
	return state->head;
}

static __always_inline __u64 state_tail(const pipe_state_t *state)
{
	return state->tail;
}

static __always_inline void state_advance_head(pipe_state_t *state, __u32 n)
{
	state->head += n;
}

static __always_inline void state_advance_tail(pipe_state_t *state, __u32 n)
{
	state->tail += n;
}

static __always_inline __u8 state_byte(const pipe_state_t *state, __u32 pos)
{
#ifdef EBPFOS_PIPE_LAYOUT_V2
	if (pos < EBPFOS_PIPE_HALF)
		return state->lower[pos];
	return state->upper[pos - EBPFOS_PIPE_HALF];
#else
	return state->bytes[pos];
#endif
}

static __always_inline void state_store(pipe_state_t *state, __u32 pos, __u8 byte)
{
#ifdef EBPFOS_PIPE_LAYOUT_V2
	if (pos < EBPFOS_PIPE_HALF)
		state->lower[pos] = byte;
	else
		state->upper[pos - EBPFOS_PIPE_HALF] = byte;
#else
	state->bytes[pos] = byte;
#endif
}

static __always_inline int pipe_iter(struct pipe_frame *frame, int write)
{
	pipe_state_t *state;
	__u8 buffer[COPY_MAX] = {};
	__u32 key = 0, amount, available, slot, other;
	__u64 requested, moved;
	long copied, sequence;
	int error;

	if (frame->version != 1 || frame->input_size != sizeof(requested) ||
	    frame->output_capacity < sizeof(moved) || !frame->object_id)
		return 22;
	__builtin_memcpy(&requested, frame->input, sizeof(requested));
	state = bpf_map_lookup_elem(&pipe_state, &key);
	if (!state)
		return 2;
	frame->status = 0;
	frame->output_size = sizeof(moved);
	if (!requested) {
		moved = 0;
		__builtin_memcpy(frame->output, &moved, sizeof(moved));
		return 0;
	}
	slot = write ? WRITE_SLOT : READ_SLOT;
	other = write ? READ_SLOT : WRITE_SLOT;
#pragma clang loop unroll(disable)
	for (int attempt = 0; attempt < 64; ++attempt) {
		error = bpf_ebpfos_effect_lock(frame->object_id);
		if (error)
			return 5;
		if (state->magic != PIPE_MAGIC ||
		    state_head(state) - state_tail(state) > EBPFOS_PIPE_CAPACITY) {
			bpf_ebpfos_effect_unlock(frame->object_id);
			return 71;
		}
		if (write && !state->readers) {
			frame->status = -32;
			goto done_locked;
		}
		available = write ? EBPFOS_PIPE_CAPACITY -
			(__u32)(state_head(state) - state_tail(state)) :
			(__u32)(state_head(state) - state_tail(state));
		if (!available && !write && !state->writers)
			goto done_locked;
		if (available) {
			amount = requested > COPY_MAX ? COPY_MAX : requested;
			if (amount > available)
				amount = available;
			if (!write) {
				for (__u32 i = 0; i < COPY_MAX; ++i) {
					if (i >= amount)
						break;
					buffer[i] = state_byte(state,
						(state_tail(state) + i) &
						(EBPFOS_PIPE_CAPACITY - 1));
				}
				copied = bpf_ebpfos_effect_copy_to_iter(
					frame->object_id, buffer, amount);
				if (copied > 0)
					state_advance_tail(state, copied);
			} else {
				copied = bpf_ebpfos_effect_copy_from_iter(
					frame->object_id, buffer, amount);
				if (copied > 0) {
					for (__u32 i = 0; i < COPY_MAX; ++i) {
						if (i >= copied)
							break;
						state_store(state,
							(state_head(state) + i) &
							(EBPFOS_PIPE_CAPACITY - 1),
							buffer[i]);
					}
					state_advance_head(state, copied);
				}
			}
			bpf_ebpfos_effect_unlock(frame->object_id);
			if (copied > 0)
				bpf_ebpfos_effect_wake(frame->object_id, other, 0);
			frame->status = copied < 0 ? copied : 0;
			moved = copied > 0 ? copied : 0;
			__builtin_memcpy(frame->output, &moved, sizeof(moved));
			return 0;
		}
		if (frame->flags & NONBLOCK) {
			frame->status = -11;
			goto done_locked;
		}
		sequence = bpf_ebpfos_effect_sequence(frame->object_id, slot);
		bpf_ebpfos_effect_unlock(frame->object_id);
		if (sequence < 0 || bpf_ebpfos_effect_wait(frame->object_id,
						       slot, sequence) < 0) {
			frame->status = -4;
			goto done;
		}
	}
	frame->status = -11;
	goto done;
done_locked:
	bpf_ebpfos_effect_unlock(frame->object_id);
done:
	moved = 0;
	__builtin_memcpy(frame->output, &moved, sizeof(moved));
	return 0;
}

SEC("syscall/ebpfos_component_call")
int pipe_provider(struct pipe_frame *frame)
{
	if (frame->method_id == READ_ITER)
		return pipe_iter(frame, 0);
	if (frame->method_id == WRITE_ITER)
		return pipe_iter(frame, 1);
	return 95;
}

char LICENSE[] SEC("license") = "GPL";
