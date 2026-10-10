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

#ifndef MAX_CAPACITY
#define MAX_CAPACITY 16
#endif

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
#ifdef MAP_BACKED
	int map = ebpfos_create_array_map(4, 3 * MAX_CAPACITY, 1, 0);

	if (map < 0) {
		printf("KFIFO_LIFECYCLE_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_symbol = "state";
	opts.map_fd = map;
#endif
	int program = ebpfos_load_program("/opt/kfifo/lifecycle.bpf.o",
		"syscall/kfifo_lifecycle", &opts);

	if (program < 0) {
		printf("KFIFO_LIFECYCLE_LOAD_REJECT errno=%d\n", errno);
#ifdef MAP_BACKED
		close(map);
#endif
		return 0;
	}
	for (uint32_t size = 2; size <= MAX_CAPACITY; size++) {
		for (uint32_t variant = 0; variant < 3; variant++) {
			struct request request = {
				.size = size,
				.n = variant == 0 ? 0 : variant == 1 ? size :
					2 * MAX_CAPACITY,
				.base = size % 5,
			};
			union bpf_attr attr = {};
			uint32_t capacity = 1, count, sum, expected;

			while (capacity <= request.size / 2)
				capacity <<= 1;
#ifdef FIXED_SIZE
			capacity = FIXED_SIZE;
#endif
			count = request.n < capacity ? request.n : capacity;
			sum = 0;
			for (uint32_t j = 0; j < count; j++)
				sum += (uint8_t)(j + 1 + request.base);
			expected = (count << 16) | ((capacity - 1) << 8) | sum;
			attr.test.prog_fd = program;
			attr.test.ctx_in = (uintptr_t)&request;
			attr.test.ctx_size_in = sizeof(request);
			if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
				printf("KFIFO_LIFECYCLE_RUN_FAIL size=%u variant=%u errno=%d\n",
					size, variant, errno);
				close(program);
#ifdef MAP_BACKED
				close(map);
#endif
				return 1;
			}
			if (attr.test.retval != expected) {
				printf("KFIFO_LIFECYCLE_MISMATCH size=%u variant=%u expected=%u actual=%u\n",
					size, variant, expected, attr.test.retval);
				close(program);
#ifdef MAP_BACKED
				close(map);
#endif
				return 1;
			}
		}
	}
	close(program);
#ifdef MAP_BACKED
	close(map);
#endif
	printf("KFIFO_LIFECYCLE_EXEC_PASS methods=3 cases=%u max_capacity=%u\n",
		3 * (MAX_CAPACITY - 1), MAX_CAPACITY);
	return 0;
}
