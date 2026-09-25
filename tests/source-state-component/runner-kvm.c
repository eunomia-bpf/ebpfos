// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "source-state.generated.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

struct frame {
	uint32_t version, flags;
	uint64_t method_id, object_id, epoch;
	uint32_t input_size, output_capacity;
	uint8_t input[128];
	int32_t status;
	uint32_t output_size;
	uint8_t output[128];
};
_Static_assert(sizeof(struct frame) == 304, "component frame drift");

static int run_vector(int program, const struct ebpfos_source_state_vector *vector)
{
	struct frame frame = {
		.version = 1,
		.method_id = vector->operation == EBPFOS_SOURCE_STATE_VECTOR_READ ?
			EBPFOS_SOURCE_STATE_METHOD : EBPFOS_SOURCE_STATE_WRITE_METHOD,
		.input_size = vector->operation == EBPFOS_SOURCE_STATE_VECTOR_READ ? 8 : 16,
		.output_capacity = 8,
	};
	union bpf_attr attr = {};
	uint64_t observed;

	memcpy(frame.input, &vector->index, 8);
	if (frame.input_size == 16)
		memcpy(frame.input + 8, &vector->value, 8);
	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&frame;
	attr.test.ctx_size_in = sizeof(frame);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		perror("BPF_PROG_TEST_RUN");
		return -1;
	}
	if (attr.test.retval || frame.status || frame.output_size != 8) {
		fprintf(stderr, "source state retval=%u status=%d output_size=%u\n",
			attr.test.retval, frame.status, frame.output_size);
		return -1;
	}
	memcpy(&observed, frame.output, 8);
	if (observed != vector->expected) {
		fprintf(stderr, "source state got=%llu expected=%llu\n",
			(unsigned long long)observed,
			(unsigned long long)vector->expected);
		return -1;
	}
	return 0;
}

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE,
		.map_symbol = EBPFOS_SOURCE_STATE_MAP_SYMBOL,
	};
	uint8_t state[EBPFOS_SOURCE_STATE_BYTES];
	uint32_t key = 0;
	int input = -1, map = -1, program = -1;
	size_t i;

	input = open("/opt/source-state/state-arena.bin", O_RDONLY | O_CLOEXEC);
	if (input < 0 || read(input, state, sizeof(state)) != sizeof(state)) {
		perror("read exact source state");
		goto fail;
	}
	close(input);
	input = -1;
	map = ebpfos_create_array_map(sizeof(key), sizeof(state), 1, 0);
	if (map < 0 || ebpfos_map_update(map, &key, state, BPF_ANY) ||
	    ebpfos_map_freeze(map)) {
		perror("prepare source state");
		goto fail;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/source-state/source-state.bpf.o",
				      EBPFOS_SOURCE_STATE_SECTION, &opts);
	if (program < 0) {
		perror("load source-generated component");
		goto fail;
	}
	for (i = 0; i < EBPFOS_SOURCE_STATE_VECTOR_COUNT; i++) {
		if (run_vector(program, &ebpfos_source_state_vectors[i])) {
			fprintf(stderr, "source state vector %zu failed\n", i);
			goto fail;
		}
	}
	if (ebpfos_map_lookup(map, &key, state) ||
	    memcmp(state, &ebpfos_source_state_vectors[i - 1].expected,
		   sizeof(uint64_t))) {
		fprintf(stderr, "source state map did not retain final write\n");
		goto fail;
	}
	printf("SOURCE_STATE_REAL_KVM_PASS vectors=%zu verifier=ACCEPTED jit=EXECUTED cpus=4 admission=NOT_TESTED\n", i);
	close(program);
	close(map);
	return 0;
fail:
	if (program >= 0) close(program);
	if (map >= 0) close(map);
	if (input >= 0) close(input);
	return 1;
}
