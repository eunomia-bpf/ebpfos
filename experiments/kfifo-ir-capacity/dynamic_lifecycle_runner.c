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
		       uint8_t data, uint8_t dest)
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
	if (value.generation != 2 || value.mask != mask || value.esize != 2 ||
	    value.produced != in || value.consumed != out ||
	    value.data[0] != data ||
	    value.dest[0] != dest ||
	    (data && value.data[1] != data + 1) ||
	    (dest && value.dest[1] != dest + 1)) {
		printf("KFIFO_DYNAMIC_LIFECYCLE_STATE_MISMATCH mask=%u actual_mask=%u in=%u actual_in=%u out=%u actual_out=%u data=%u actual_data=%u dest=%u actual_dest=%u\n",
		       mask, value.mask, in, value.produced, out, value.consumed,
		       data, value.data[0], dest, value.dest[0]);
		return 1;
	}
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
	if (run(program, 16, 0, 0, 7) || check_state(map, 7, 0, 0, 0, 0) ||
	    run(program, 16, 1, 3, 1) || check_state(map, 7, 1, 0, 3, 0) ||
	    run(program, 16, 2, 0, 1) || check_state(map, 7, 1, 1, 3, 3) ||
	    run(program, 32, 0, 0, 15) || check_state(map, 15, 0, 0, 0, 0) ||
	    run(program, 32, 1, 19, 1) || check_state(map, 15, 1, 0, 19, 0) ||
	    run(program, 32, 2, 0, 1) || check_state(map, 15, 1, 1, 19, 19)) {
		close(program);
		close(map);
		return 1;
	}
	puts("KFIFO_DYNAMIC_LIFECYCLE_EXEC_PASS methods=3 sizes=2 calls=6 map_checks=6");
	close(program);
	close(map);
	return 0;
}
