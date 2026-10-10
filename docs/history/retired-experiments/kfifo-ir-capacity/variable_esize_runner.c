// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t size, esize, op, base;
};
struct state_value {
	uint32_t generation, consumed, produced, mask, esize;
	uint8_t data[32], source[32], dest[32];
};

static int run(int program, uint32_t size, uint32_t esize,
	       uint32_t op, uint32_t base, uint32_t expected)
{
	struct request request = { size, esize, op, base };
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_VARIABLE_ESIZE_RUN_FAIL size=%u esize=%u op=%u errno=%d\n",
		       size, esize, op, errno);
		return 1;
	}
	if (attr.test.retval != expected) {
		printf("KFIFO_VARIABLE_ESIZE_RETURN_MISMATCH size=%u esize=%u op=%u expected=%u actual=%u\n",
		       size, esize, op, expected, attr.test.retval);
		return 1;
	}
	return 0;
}

static int check_state(int map, uint32_t mask, uint32_t esize,
		       uint32_t in, uint32_t out, uint8_t data, uint8_t dest)
{
	struct state_value value = {};
	uint32_t key = 0;
	union bpf_attr attr = {};

	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_VARIABLE_ESIZE_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
	if (value.generation != 2 || value.mask != mask ||
	    value.esize != esize || value.produced != in ||
	    value.consumed != out || value.data[0] != data ||
	    value.dest[0] != dest ||
	    value.data[1] != (esize == 2 && data ? data + 1 : 0) ||
	    value.dest[1] != (esize == 2 && dest ? dest + 1 : 0)) {
		printf("KFIFO_VARIABLE_ESIZE_STATE_MISMATCH mask=%u actual_mask=%u esize=%u actual_esize=%u in=%u actual_in=%u out=%u actual_out=%u data=%u actual_data=%u dest=%u actual_dest=%u\n",
		       mask, value.mask, esize, value.esize, in, value.produced,
		       out, value.consumed, data, value.data[0], dest,
		       value.dest[0]);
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
	const uint32_t sizes[] = {16, 32}, esizes[] = {1, 2};
	int map = ebpfos_create_array_map(4, sizeof(struct state_value), 1, 0);
	int program;

	if (map < 0) {
		printf("KFIFO_VARIABLE_ESIZE_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_symbol = "state";
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/kfifo/variable_esize.bpf.o",
				      "syscall/kfifo_variable_esize", &opts);
	if (program < 0) {
		printf("KFIFO_VARIABLE_ESIZE_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	for (size_t s = 0; s < 2; s++) {
		for (size_t e = 0; e < 2; e++) {
			uint32_t size = sizes[s], esize = esizes[e];
			uint32_t mask = size / esize - 1;

			if (run(program, size, esize, 0, 0, mask) ||
			    check_state(map, mask, esize, 0, 0, 0, 0)
#if defined(INIT_OUT)
			    ||
			    run(program, size, esize, 2, 0, 0) ||
			    check_state(map, mask, esize, 0, 0, 0, 0)
#elif !defined(INIT_ONLY)
			    ||
			    run(program, size, esize, 1, 3, 1) ||
			    check_state(map, mask, esize, 1, 0, 3, 0)
#ifndef INIT_IN
			    ||
			    run(program, size, esize, 2, 0, 1) ||
			    check_state(map, mask, esize, 1, 1, 3, 3)
#endif
#endif
			    ) {
				close(program);
				close(map);
				return 1;
			}
		}
	}
#ifdef INIT_ONLY
	puts("KFIFO_VARIABLE_ESIZE_INIT_PASS methods=1 variants=4 calls=4 map_checks=4");
#elif defined(INIT_IN)
	puts("KFIFO_VARIABLE_ESIZE_IN_PASS methods=2 variants=4 calls=8 map_checks=8");
#elif defined(INIT_OUT)
	puts("KFIFO_VARIABLE_ESIZE_OUT_PASS methods=2 variants=4 calls=8 map_checks=8");
#else
	puts("KFIFO_VARIABLE_ESIZE_EXEC_PASS methods=3 variants=4 calls=12 map_checks=12");
#endif
	close(program);
	close(map);
	return 0;
}
