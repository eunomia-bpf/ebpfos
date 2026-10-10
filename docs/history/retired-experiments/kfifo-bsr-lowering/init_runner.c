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

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
	const uint32_t sizes[] = {1, 2, 3, 4, 5, 8, 15, 16, 31, 32, 63, 64};
	int program = ebpfos_load_program("/opt/kfifo/init.bpf.o",
		"syscall/kfifo_init_probe", &opts);

	if (program < 0) {
		printf("KFIFO_BSR_LOAD_REJECT errno=%d\n", errno);
		return 0;
	}
	for (size_t i = 0; i < sizeof(sizes) / sizeof(sizes[0]); i++) {
		struct request request = {.size = sizes[i]};
		union bpf_attr attr = {};
		uint32_t power = 1;
		uint32_t expected;

		while (power <= sizes[i] / 2)
			power <<= 1;
		expected = sizes[i] == 1 ? 0 : power - 1;
		attr.test.prog_fd = program;
		attr.test.ctx_in = (uintptr_t)&request;
		attr.test.ctx_size_in = sizeof(request);
		if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
			printf("KFIFO_BSR_RUN_FAIL size=%u errno=%d\n",
				request.size, errno);
			close(program);
			return 1;
		}
		if (attr.test.retval != expected) {
			printf("KFIFO_BSR_MISMATCH size=%u expected=%u actual=%u\n",
				request.size, expected, attr.test.retval);
			close(program);
			return 1;
		}
	}
	close(program);
	puts("KFIFO_BSR_EXEC_PASS cases=12");
	return 0;
}
