// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t size, n, base;
};

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
	const struct request cases[] = {
		{2, 0, 0}, {2, 1, 0}, {3, 3, 0}, {4, 7, 0},
		{5, 2, 3}, {7, 8, 0}, {8, 16, 1}, {15, 7, 0},
		{16, 16, 0}, {16, 32, 0},
	};
	int program = ebpfos_load_program("/opt/kfifo/lifecycle.bpf.o",
		"syscall/kfifo_lifecycle", &opts);

	if (program < 0) {
		printf("KFIFO_LIFECYCLE_LOAD_REJECT errno=%d\n", errno);
		return 0;
	}
	for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
		union bpf_attr attr = {};
		uint32_t capacity = 1, count, sum, expected;

		while (capacity <= cases[i].size / 2)
			capacity <<= 1;
#ifdef FIXED_SIZE
		capacity = FIXED_SIZE;
#endif
		count = cases[i].n < capacity ? cases[i].n : capacity;
		sum = count * (count + 1) / 2 + count * cases[i].base;
		expected = (count << 16) | ((capacity - 1) << 8) | sum;
		attr.test.prog_fd = program;
		attr.test.ctx_in = (uintptr_t)&cases[i];
		attr.test.ctx_size_in = sizeof(cases[i]);
		if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
			printf("KFIFO_LIFECYCLE_RUN_FAIL case=%zu errno=%d\n", i, errno);
			close(program);
			return 1;
		}
		if (attr.test.retval != expected) {
			printf("KFIFO_LIFECYCLE_MISMATCH case=%zu expected=%u actual=%u\n",
				i, expected, attr.test.retval);
			close(program);
			return 1;
		}
	}
	close(program);
	puts("KFIFO_LIFECYCLE_EXEC_PASS methods=3 cases=10");
	return 0;
}
