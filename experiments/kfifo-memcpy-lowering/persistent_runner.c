// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t op, n, base;
};

struct state_value {
	uint32_t in, out;
	uint8_t data[16], observed[16];
};

static int run_method(int program, uint32_t op, uint32_t n, uint32_t base)
{
	struct request request = {.op = op, .n = n, .base = base};
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_PERSISTENT_RUN_FAIL op=%u n=%u errno=%d\n",
			op, n, errno);
		return -1;
	}
	return (int)attr.test.retval;
}

static int check_state(int map, uint32_t expected_in, uint32_t expected_out,
			const uint8_t *expected, uint32_t count)
{
	union bpf_attr attr = {};
	struct state_value value;
	uint32_t key = 0;

	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_PERSISTENT_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
	if (value.in != expected_in || value.out != expected_out) {
		printf("KFIFO_PERSISTENT_COUNTER_MISMATCH in=%u out=%u expected_in=%u expected_out=%u\n",
			value.in, value.out, expected_in, expected_out);
		return 1;
	}
	for (uint32_t i = 0; i < count; i++) {
		if (value.observed[i] != expected[i]) {
			printf("KFIFO_PERSISTENT_BYTE_MISMATCH index=%u actual=%u expected=%u\n",
				i, value.observed[i], expected[i]);
			return 1;
		}
	}
	for (uint32_t i = count; i < 16; i++) {
		if (value.observed[i]) {
			printf("KFIFO_PERSISTENT_TAIL_MISMATCH index=%u actual=%u\n",
				i, value.observed[i]);
			return 1;
		}
	}
	return 0;
}

static int run_scenario(int map, int program, uint32_t seed)
{
	uint8_t first[10], second[12];
	for (uint32_t i = 0; i < 10; i++)
		first[i] = (uint8_t)(i + 1);
	for (uint32_t i = 0; i < 12; i++)
		second[i] = (uint8_t)(i + 11);

	if (run_method(program, 1, seed, 0) != 0 ||
	    check_state(map, seed, seed, first, 0) ||
	    run_method(program, 2, 12, 0) != 12 ||
	    check_state(map, seed + 12, seed, first, 0) ||
	    run_method(program, 3, 10, 0) != 10 ||
	    check_state(map, seed + 12, seed + 10, first, 10) ||
	    run_method(program, 2, 10, 12) != 10 ||
	    check_state(map, seed + 22, seed + 10, first, 10) ||
	    run_method(program, 3, 12, 0) != 12 ||
	    check_state(map, seed + 22, seed + 22, second, 12)) {
		printf("KFIFO_PERSISTENT_SCENARIO_FAIL seed=%u\n", seed);
		return 1;
	}
	return 0;
}

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "state",
	};
	int map = ebpfos_create_array_map(4, 40, 1, 0);
	int program;

	if (map < 0) {
		printf("KFIFO_PERSISTENT_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/kfifo/persistent.bpf.o",
		"syscall/kfifo_persistent", &opts);
	if (program < 0) {
		printf("KFIFO_PERSISTENT_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	if (run_scenario(map, program, 0) ||
	    run_scenario(map, program, UINT32_MAX - 7)) {
		close(program);
		close(map);
		return 1;
	}
	close(program);
	close(map);
	puts("KFIFO_PERSISTENT_EXEC_PASS methods=2 scenarios=2 calls=10");
	return 0;
}
