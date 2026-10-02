// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t size, n, base, op;
};

#ifdef UNIT_REQUEST
struct state_value {
#if defined(STATE_LAYOUT_V2) || defined(STATE_LAYOUT_V3)
	uint32_t generation;
#endif
#ifdef STATE_LAYOUT_V3
	uint32_t consumed, produced, mask, esize;
#define MAP_IN produced
#define MAP_OUT consumed
#else
	uint32_t in, out, mask, esize;
#define MAP_IN in
#define MAP_OUT out
#endif
	uint8_t data[16], source[16], dest[16];
};

static int check_state(int map, uint32_t in, uint32_t out,
		       int data_index, uint8_t expected_byte)
{
	struct state_value value = {};
	uint32_t key = 0;
	union bpf_attr attr = {};

	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_PERSISTENT_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
	if (value.MAP_IN != in || value.MAP_OUT != out || value.mask != 15 ||
	    value.esize != 1 ||
#if defined(STATE_LAYOUT_V2) || defined(STATE_LAYOUT_V3)
	    value.generation != 2 ||
#endif
	    (data_index >= 0 && value.data[data_index] != expected_byte)) {
		printf("KFIFO_PERSISTENT_STATE_MISMATCH expected_in=%u actual_in=%u expected_out=%u actual_out=%u expected_byte=%u actual_byte=%u\n",
		       in, value.MAP_IN, out, value.MAP_OUT, expected_byte,
		       data_index >= 0 ? value.data[data_index] : 0);
		return 1;
	}
	return 0;
}
#endif

static int run(const int programs[3], uint32_t op, uint32_t n, uint32_t base,
	       uint32_t expected)
{
	struct request request = { .size = 16, .n = n, .base = base, .op = op };
	union bpf_attr attr = {};

	attr.test.prog_fd = programs[op == 3 ? 0 : op];
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_PERSISTENT_RUN_FAIL op=%u errno=%d\n", op, errno);
		return 1;
	}
	if (attr.test.retval != expected) {
		printf("KFIFO_PERSISTENT_MISMATCH op=%u expected=%u actual=%u\n",
		       op, expected, attr.test.retval);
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
	int programs[3] = { -1, -1, -1 };

	if (map < 0) {
		printf("KFIFO_PERSISTENT_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_symbol = "state";
	opts.map_fd = map;
#ifdef SPLIT_METHODS
	const char *sections[3] = {
		"syscall/kfifo_init", "syscall/kfifo_in", "syscall/kfifo_out"
	};
	for (int i = 0; i < 3; i++) {
		programs[i] = ebpfos_load_program("/opt/kfifo/lifecycle.bpf.o",
						sections[i], &opts);
		if (programs[i] < 0) {
			printf("KFIFO_PERSISTENT_LOAD_REJECT section=%s errno=%d\n",
			       sections[i], errno);
			for (int j = 0; j < i; j++)
				close(programs[j]);
			close(map);
			return 0;
		}
	}
#else
	programs[0] = ebpfos_load_program("/opt/kfifo/lifecycle.bpf.o",
					"syscall/kfifo_lifecycle", &opts);
	if (programs[0] < 0) {
		printf("KFIFO_PERSISTENT_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	programs[1] = programs[2] = programs[0];
#endif
#ifdef UNIT_REQUEST
	if (run(programs, 0, 0, 0, 15) ||
	    check_state(map, 0, 0, -1, 0) ||
	    run(programs, 2, 1, 0, 0) ||
	    run(programs, 1, 1, 3, 1) ||
	    check_state(map, 1, 0, 0, 3) ||
	    run(programs, 2, 1, 3, 1) ||
	    check_state(map, 1, 1, 0, 3) ||
	    run(programs, 3, 0, 0, 0) ||
	    check_state(map, 0xffffffffU, 0xffffffffU, 0, 3) ||
	    run(programs, 2, 1, 0, 0) ||
	    run(programs, 1, 1, 19, 1) ||
	    check_state(map, 0, 0xffffffffU, 15, 19) ||
	    run(programs, 2, 1, 19, 1) ||
	    check_state(map, 0, 0, 15, 19)) {
#else
	if (run(programs, 0, 0, 0, 15) ||
#ifdef EXACT_BATCH
	    run(programs, 1, 16, 3, 16) ||
	    run(programs, 2, 16, 3, 16) ||
#else
	    run(programs, 1, 12, 3, 12) ||
	    run(programs, 2, 12, 3, 12) ||
#endif
	    run(programs, 3, 0, 0, 0) ||
	    run(programs, 1, 16, 19, 16) ||
	    run(programs, 2, 16, 19, 16)) {
#endif
		close(programs[0]);
#ifdef SPLIT_METHODS
		close(programs[1]);
		close(programs[2]);
#endif
		close(map);
		return 1;
	}
#ifdef UNIT_REQUEST
	printf("KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=8 map_checks=6\n");
#else
	printf("KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=6\n");
#endif
	close(programs[0]);
#ifdef SPLIT_METHODS
	close(programs[1]);
	close(programs[2]);
#endif
	close(map);
	return 0;
}
