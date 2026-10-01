// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t method;
	uint32_t n;
};

static int run_method(int program, uint32_t method, uint32_t n)
{
	struct request request = { method, n };
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
		printf("KFIFO_RUN_FAIL method=%u errno=%d\n", method, errno);
		return -1;
	}
	return attr.test.retval;
}

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "state",
	};
	int map, program, init, short_read, long_read;

	map = ebpfos_create_array_map(4, 24, 1, 0);
	if (map < 0) {
		printf("KFIFO_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/kfifo/linear.bpf.o",
		"syscall/kfifo_linear_probe", &opts);
	if (program < 0) {
		printf("KFIFO_LOAD_FAIL errno=%d\n", errno);
		close(map);
		return 1;
	}
	init = run_method(program, 1, 0);
	short_read = run_method(program, 2, 2);
	long_read = run_method(program, 2, 10);
	printf("KFIFO_RESULT init=%d short=%d long=%d\n",
		init, short_read, long_read);
	close(program);
	close(map);
	if (init || short_read != 0x00020002 || long_read != 0x00040002)
		return 1;
	puts("KFIFO_SOURCE_METHOD_PASS");
	return 0;
}
