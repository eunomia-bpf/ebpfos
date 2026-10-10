// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t n, base;
};

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
	const uint32_t lengths[] = {0, 1, 2, 7, 15, 16, 17, 32};
	int program = ebpfos_load_program("/opt/kfifo/roundtrip.bpf.o",
		"syscall/kfifo_roundtrip", &opts);

	if (program < 0) {
		printf("KFIFO_ROUNDTRIP_LOAD_REJECT errno=%d\n", errno);
		return 0;
	}
	for (size_t i = 0; i < sizeof(lengths) / sizeof(lengths[0]); i++) {
		struct request request = {.n = lengths[i], .base = 0};
		union bpf_attr attr = {};
		uint32_t count = lengths[i] < 16 ? lengths[i] : 16;
		uint32_t expected = (count << 16) | (count << 8) |
			(count * (count + 1) / 2);

		attr.test.prog_fd = program;
		attr.test.ctx_in = (uintptr_t)&request;
		attr.test.ctx_size_in = sizeof(request);
		if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
			printf("KFIFO_ROUNDTRIP_RUN_FAIL n=%u errno=%d\n",
				request.n, errno);
			close(program);
			return 1;
		}
		if (attr.test.retval != expected) {
			printf("KFIFO_ROUNDTRIP_MISMATCH n=%u expected=%u actual=%u\n",
				request.n, expected, attr.test.retval);
			close(program);
			return 1;
		}
	}
	close(program);
	puts("KFIFO_ROUNDTRIP_EXEC_PASS methods=2 cases=8");
	return 0;
}
