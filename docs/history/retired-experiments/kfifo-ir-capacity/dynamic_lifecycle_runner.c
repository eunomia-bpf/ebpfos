// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t size, op, base;
};
struct state_value {
#ifdef STATE_LAYOUT_V2
	uint32_t epoch;
#endif
	uint32_t generation, consumed, produced, mask, esize;
	uint8_t data[32], source[32], dest[32];
};

static int run(int program, uint32_t size, uint32_t op,
	       uint32_t base, uint32_t expected)
{
	struct request request = { size, op, base };
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_DYNAMIC_LIFECYCLE_RUN_FAIL size=%u op=%u errno=%d\n",
		       size, op, errno);
		return 1;
	}
	if (attr.test.retval != expected) {
		printf("KFIFO_DYNAMIC_LIFECYCLE_RETURN_MISMATCH size=%u op=%u expected=%u actual=%u\n",
		       size, op, expected, attr.test.retval);
		return 1;
	}
	return 0;
}

static int check_state(int map, uint32_t mask, uint32_t in, uint32_t out,
		       uint32_t data_index, uint8_t data, uint8_t dest)
{
	struct state_value value = {};
	uint32_t key = 0;
	union bpf_attr attr = {};

	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_DYNAMIC_LIFECYCLE_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
	if (value.generation != 2 ||
#ifdef STATE_LAYOUT_V2
	    value.epoch != 2 ||
#endif
	    value.mask != mask || value.esize != 2 ||
	    value.produced != in || value.consumed != out ||
	    data_index >= sizeof(value.data) ||
	    value.data[data_index] != data ||
	    value.dest[0] != dest ||
	    (data && value.data[data_index + 1] != data + 1) ||
	    (dest && value.dest[1] != dest + 1)) {
		printf("KFIFO_DYNAMIC_LIFECYCLE_STATE_MISMATCH mask=%u actual_mask=%u in=%u actual_in=%u out=%u actual_out=%u data_index=%u data=%u actual_data=%u dest=%u actual_dest=%u\n",
		       mask, value.mask, in, value.produced, out, value.consumed,
		       data_index, data,
		       data_index < sizeof(value.data) ? value.data[data_index] : 0,
		       dest, value.dest[0]);
		return 1;
	}
	return 0;
}

static int exercise_size(int program, int map, uint32_t size)
{
	uint32_t elements = size / 2, mask = elements - 1;
	uint8_t last = 3 + 2 * (elements - 1);

	if (run(program, size, 0, 0, mask) ||
	    check_state(map, mask, 0, 0, 0, 0, 0))
		return 1;
	for (uint32_t i = 0; i < elements; i++) {
		uint8_t first = 3 + 2 * i;
		if (run(program, size, 1, first, 1) ||
		    check_state(map, mask, i + 1, 0, 2 * i, first, 0))
			return 1;
	}
	if (run(program, size, 1, 100, 0) ||
	    check_state(map, mask, elements, 0, 2 * (elements - 1), last, 0))
		return 1;
	for (uint32_t i = 0; i < elements; i++) {
		uint8_t first = 3 + 2 * i;
		if (run(program, size, 2, 0, 1) ||
		    check_state(map, mask, elements, i + 1, 2 * i, first, first))
			return 1;
	}
	if (run(program, size, 2, 0, 0) ||
	    check_state(map, mask, elements, elements,
			2 * (elements - 1), last, last))
		return 1;
	if (run(program, size, 1, 61, 1) ||
	    check_state(map, mask, elements + 1, elements, 0, 61, last) ||
	    run(program, size, 2, 0, 1) ||
	    check_state(map, mask, elements + 1, elements + 1, 0, 61, 61))
		return 1;
	return 0;
}

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
	int map = ebpfos_create_array_map(4, sizeof(struct state_value), 1, 0);
	int program;

	if (map < 0) {
		printf("KFIFO_DYNAMIC_LIFECYCLE_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_symbol = "state";
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/kfifo/dynamic_lifecycle.bpf.o",
				      "syscall/kfifo_dynamic_lifecycle", &opts);
	if (program < 0) {
		printf("KFIFO_DYNAMIC_LIFECYCLE_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	if (exercise_size(program, map, 16) || exercise_size(program, map, 32)) {
		close(program);
		close(map);
		return 1;
	}
	puts("KFIFO_DYNAMIC_LIFECYCLE_EXEC_PASS methods=3 sizes=2 calls=58 map_checks=58 full_empty_wrap=2");
	close(program);
	close(map);
	return 0;
}
