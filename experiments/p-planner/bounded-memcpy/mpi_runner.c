// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint64_t limb;
	uint32_t capacity, expected_size, expected_rc, expected_sign;
	uint8_t expected[8];
};

int main(void)
{
	static const uint64_t limbs[] = {
		0, 1, 0x80, 0x1234, 0x123456, 0x123456789abcdef0ULL
	};
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
	int program = ebpfos_load_program("/opt/mpi/read.bpf.o",
		"syscall/mpi_read_probe", &opts);
	unsigned cases = 0;

	if (program < 0) {
		printf("MPI_COPY_LOAD_REJECT errno=%d\n", errno);
		return 1;
	}
	for (unsigned i = 0; i < sizeof(limbs) / sizeof(limbs[0]); i++) {
		for (unsigned short_buffer = 0; short_buffer < 2; short_buffer++) {
			struct request request = {.limb = limbs[i], .capacity = 8,
				.expected_sign = 1};
			union bpf_attr attr = {};
			uint64_t value = limbs[i];
			uint32_t size = 0;

			while (value) {
				size++;
				value >>= 8;
			}
			request.expected_size = size;
			if (short_buffer) {
				request.capacity = size ? size - 1 : 0;
				if (size)
					request.expected_rc = (uint32_t)-EOVERFLOW;
			}
			for (unsigned byte = 0; byte < size && !request.expected_rc; byte++)
				request.expected[byte] = (uint8_t)(limbs[i] >> (8 * (size - 1 - byte)));
			for (unsigned byte = request.expected_rc ? 0 : size; byte < 8; byte++)
				request.expected[byte] = 0xa5;
			attr.test.prog_fd = program;
			attr.test.ctx_in = (uintptr_t)&request;
			attr.test.ctx_size_in = sizeof(request);
			if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
				printf("MPI_COPY_RUN_FAIL limb=%u short=%u errno=%d\n",
					i, short_buffer, errno);
				close(program);
				return 1;
			}
			if (attr.test.retval) {
				printf("MPI_COPY_MISMATCH limb=%u short=%u code=%u\n",
					i, short_buffer, attr.test.retval);
				close(program);
				return 1;
			}
			cases++;
		}
	}
	close(program);
	printf("MPI_COPY_EXEC_PASS cases=%u\n", cases);
	return 0;
}
