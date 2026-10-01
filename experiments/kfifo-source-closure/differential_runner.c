// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

struct __kfifo {
	uint32_t in, out, mask, esize;
	void *data;
};

struct request {
	uint32_t in, out, mask, n;
};

extern uint32_t __kfifo_out_linear(struct __kfifo *fifo,
					 uint32_t *tail, uint32_t n);

/* The unchanged Kbuild IR uses the kernel return thunk on x86. */
__attribute__((naked)) void __x86_return_thunk(void)
{
	__asm__ volatile("ret");
}

static uint32_t next_random(uint32_t *state)
{
	uint32_t x = *state;

	x ^= x << 13;
	x ^= x >> 17;
	x ^= x << 5;
	return *state = x;
}

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "state",
	};
	uint32_t seed = 0x6b666966;
	int map, program;

	map = ebpfos_create_array_map(4, 24, 1, 0);
	if (map < 0) {
		printf("KFIFO_DIFF_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/kfifo/differential.bpf.o",
		"syscall/kfifo_differential", &opts);
	if (program < 0) {
		printf("KFIFO_DIFF_LOAD_FAIL errno=%d\n", errno);
		close(map);
		return 1;
	}
	for (uint32_t i = 0; i < 512; i++) {
		uint32_t size = 1u << ((i % 10) + 1);
		uint32_t used = next_random(&seed) % (size + 1);
		uint32_t out = i < 4 ? UINT32_MAX - i : next_random(&seed);
		uint32_t n = next_random(&seed) % (2 * size + 1);

		if (i % 16 == 0)
			used = 0;
		if (i % 16 == 1)
			used = size;
		if (i % 16 == 2)
			n = 0;
		if (i % 16 == 3)
			n = 2 * size;
		struct request request = {
			.in = out + used,
			.out = out,
			.mask = size - 1,
			.n = n,
		};
		struct __kfifo fifo = {
			.in = request.in, .out = request.out,
			.mask = request.mask, .esize = 1,
		};
		union bpf_attr attr = {};
		uint32_t tail = 0;
		uint32_t count = __kfifo_out_linear(&fifo, &tail, request.n);
		uint32_t native_result = (count << 16) | tail;

		attr.test.prog_fd = program;
		attr.test.ctx_in = (uintptr_t)&request;
		attr.test.ctx_size_in = sizeof(request);
		if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr))) {
			printf("KFIFO_DIFF_RUN_FAIL case=%u errno=%d\n", i, errno);
			close(program);
			close(map);
			return 1;
		}
		if (attr.test.retval != native_result) {
			printf("KFIFO_DIFF_MISMATCH case=%u in=%u out=%u mask=%u n=%u native=%u bpf=%u\n",
				i, request.in, request.out, request.mask, request.n,
				native_result, attr.test.retval);
			close(program);
			close(map);
			return 1;
		}
	}
	close(program);
	close(map);
	puts("KFIFO_DIFF_PASS cases=512 seed=0x6b666966");
	return 0;
}
