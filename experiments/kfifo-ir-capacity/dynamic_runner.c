// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t size;
};
struct state_value {
	uint32_t generation, consumed, produced, mask, esize;
	uint8_t data[32];
};

static int check_call(int program, int map, uint32_t size, uint32_t mask)
{
	struct request request = { .size = size };
	struct state_value value = {};
	uint32_t key = 0;
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_DYNAMIC_RUN_FAIL size=%u errno=%d\n", size, errno);
		return 1;
	}
	if (attr.test.retval != mask) {
		printf("KFIFO_DYNAMIC_RETURN_MISMATCH size=%u expected=%u actual=%u\n",
		       size, mask, attr.test.retval);
		return 1;
	}
	attr = (union bpf_attr){};
	attr.map_fd = map;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)&value;
	if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr))) {
		printf("KFIFO_DYNAMIC_LOOKUP_FAIL errno=%d\n", errno);
		return 1;
	}
	if (value.produced != 0 || value.consumed != 0 ||
	    value.mask != mask || value.esize != 2) {
		printf("KFIFO_DYNAMIC_STATE_MISMATCH size=%u produced=%u consumed=%u mask=%u esize=%u\n",
		       size, value.produced, value.consumed, value.mask,
		       value.esize);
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
		printf("KFIFO_DYNAMIC_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_symbol = "state";
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/kfifo/dynamic.bpf.o",
				      "syscall/kfifo_dynamic", &opts);
	if (program < 0) {
		printf("KFIFO_DYNAMIC_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	if (check_call(program, map, 16, 7) ||
	    check_call(program, map, 32, 15)) {
		close(program);
		close(map);
		return 1;
	}
	puts("KFIFO_DYNAMIC_EXEC_PASS sizes=2 calls=2 map_checks=2");
	close(program);
	close(map);
	return 0;
}
