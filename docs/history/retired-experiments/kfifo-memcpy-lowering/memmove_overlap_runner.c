// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

struct request {
	uint32_t source, dest, length, seed;
};
struct state_value {
	uint8_t data[32];
};

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
	uint32_t key = 0, cases = 0;
	int map = ebpfos_create_array_map(4, sizeof(struct state_value), 1, 0);
	int program;

	if (map < 0) {
		printf("MEMMOVE_OVERLAP_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_symbol = "state";
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/memmove/overlap.bpf.o",
				      "syscall/memmove_overlap", &opts);
	if (program < 0) {
		printf("MEMMOVE_OVERLAP_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	for (uint32_t source = 0; source < 16; source++)
		for (uint32_t dest = 0; dest < 16; dest++)
			for (uint32_t length = 0; length <= 16; length++) {
				struct request request = { source, dest, length, cases };
				struct state_value actual = {}, expected = {};
				union bpf_attr attr = {};
				const char *step;

				for (uint32_t i = 0; i < 32; i++)
					actual.data[i] = expected.data[i] =
						(uint8_t)(i * 7 + cases);
#ifdef STACK_SOURCE
				uint8_t source_buffer[32];
				for (uint32_t i = 0; i < 32; i++)
					source_buffer[i] = (uint8_t)(i * 11 + cases);
				memmove(expected.data + dest,
					source_buffer + source, length);
#else
				memmove(expected.data + dest,
					expected.data + source, length);
#endif
				attr.test.prog_fd = program;
				attr.test.ctx_in = (uintptr_t)&request;
				attr.test.ctx_size_in = sizeof(request);
				step = "test_run";
				if (syscall(__NR_bpf, BPF_PROG_TEST_RUN,
					    &attr, sizeof(attr)))
					goto syscall_fail;
				if (attr.test.retval != 0)
					goto mismatch;
				memset(&attr, 0, sizeof(attr));
				attr.map_fd = map;
				attr.key = (uintptr_t)&key;
				attr.value = (uintptr_t)&actual;
				step = "lookup";
				if (syscall(__NR_bpf, BPF_MAP_LOOKUP_ELEM,
					    &attr, sizeof(attr)))
					goto syscall_fail;
				if (memcmp(&actual, &expected, sizeof(actual)))
					goto mismatch;
				cases++;
				continue;
			syscall_fail:
				printf("MEMMOVE_OVERLAP_SYSCALL_FAIL step=%s src=%u dst=%u len=%u errno=%d\n",
				       step, source, dest, length, errno);
				close(program);
				close(map);
				return 1;
			mismatch:
				printf("MEMMOVE_OVERLAP_MISMATCH src=%u dst=%u len=%u\n",
				       source, dest, length);
				close(program);
				close(map);
				return 1;
			}
	printf("MEMMOVE_OVERLAP_EXEC_PASS cases=%u\n", cases);
	close(program);
	close(map);
	return 0;
}
