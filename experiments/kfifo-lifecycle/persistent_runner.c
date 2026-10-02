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

static int run(int program, uint32_t op, uint32_t n, uint32_t base,
	       uint32_t expected)
{
	struct request request = { .size = 16, .n = n, .base = base, .op = op };
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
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
	int map = ebpfos_create_array_map(4, 64, 1, 0);
	int program;

	if (map < 0) {
		printf("KFIFO_PERSISTENT_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_symbol = "state";
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/kfifo/lifecycle.bpf.o",
				      "syscall/kfifo_lifecycle", &opts);
	if (program < 0) {
		printf("KFIFO_PERSISTENT_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	if (run(program, 0, 0, 0, 15) ||
	    run(program, 1, 12, 3, 12) ||
	    run(program, 2, 12, 3, 12) ||
	    run(program, 3, 0, 0, 0) ||
	    run(program, 1, 16, 19, 16) ||
	    run(program, 2, 16, 19, 16)) {
		close(program);
		close(map);
		return 1;
	}
	printf("KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=6\n");
	close(program);
	close(map);
	return 0;
}
