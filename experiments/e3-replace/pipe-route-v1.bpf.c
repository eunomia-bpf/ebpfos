// SPDX-License-Identifier: GPL-2.0
/* Adapt the clean pipe state machine to the admitted component-call ABI. */
#include <linux/bpf.h>
#include "../../components/clean/pipe/pipe.bpf.c"

struct route_frame {
	__u32 version, flags;
	__u64 method_id, object_id, epoch;
	__u32 input_size, output_capacity;
	__u8 input[128];
	__s32 status;
	__u32 output_size;
	__u8 output[128];
};

SEC("syscall/ebpfos_component_call")
int pipe_route_v1(struct route_frame *frame)
{
	struct clean_pipe_state *state;
	__u32 key = 0, requested, amount, available;
	__u64 requested64, moved;

	if (frame->version != 1 || frame->flags || !frame->object_id ||
	    frame->input_size < sizeof(requested64) ||
	    frame->output_capacity < 128)
		return 22;
	__builtin_memcpy(&requested64, frame->input, sizeof(requested64));
	requested = requested64 > 128 ? 128 : requested64;
	state = bpf_map_lookup_elem(&pipe_state_map, &key);
	if (!state || state->magic != CLEAN_PIPE_STATE_MAGIC ||
	    state->version != CLEAN_PIPE_STATE_VERSION ||
	    occupancy(state) > CLEAN_PIPE_MAX_BYTES)
		return 71;
	frame->status = 0;
	if (frame->method_id == 1) {
		available = occupancy(state);
		amount = requested < available ? requested : available;
		if (!amount && state->writers) {
			frame->status = -11;
			return 0;
		}
		if (amount)
			ring_read(state, frame->output, amount);
		frame->output_size = amount;
		return 0;
	}
	if (frame->method_id != 2 || frame->input_size > 128)
		return 22;
	if (!state->readers) {
		frame->status = -32;
		return 0;
	}
	amount = frame->input_size - sizeof(requested64);
	if (amount > requested)
		amount = requested;
	available = CLEAN_PIPE_MAX_BYTES - occupancy(state);
	if (amount > available)
		amount = available;
	if (!amount && requested) {
		frame->status = -11;
		return 0;
	}
	if (amount)
		ring_write(state, frame->input + sizeof(requested64), amount);
	moved = amount;
	__builtin_memcpy(frame->output, &moved, sizeof(moved));
	frame->output_size = sizeof(moved);
	return 0;
}
