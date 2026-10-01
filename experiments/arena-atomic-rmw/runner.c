// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ARENA_BASE (UINT64_C(1) << 44)

static int bpf_call(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int run_method(int fd, uint32_t method)
{
	union bpf_attr attr = {};
	struct {
		uint32_t method;
		uint32_t delta;
	} request = { method, 0 };

	attr.test.prog_fd = fd;
	attr.test.ctx_in = (uintptr_t)&request;
	attr.test.ctx_size_in = sizeof(request);
	if (bpf_call(BPF_PROG_TEST_RUN, &attr)) {
		printf("ATOMIC_RUN_FAIL method=%u errno=%d\n", method, errno);
		return -1;
	}
	return attr.test.retval;
}

int main(void)
{
	struct ebpfos_kfunc_relocation alloc = {
		"bpf_arena_alloc_pages", ARENA_ALLOC_BTF_ID,
		EBPFOS_BPF_RELOC_KFUNC,
	};
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "arena",
		.kfuncs = &alloc,
		.kfunc_count = 1,
	};
	union bpf_attr attr = {};
	int map, program, init, first, second, after_add, old_sub, final;
	int zero_add_before, zero_add_after;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map = bpf_call(BPF_MAP_CREATE, &attr);
	if (map < 0) {
		printf("ATOMIC_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/atomic/provider.bpf.o",
		"syscall/atomic_rmw", &opts);
	if (program < 0) {
		printf("ATOMIC_LOAD_FAIL errno=%d\n", errno);
		close(map);
		return 1;
	}
	init = run_method(program, 1);
	first = run_method(program, 2);
	second = run_method(program, 2);
	after_add = run_method(program, 3);
	zero_add_before = run_method(program, 5);
	old_sub = run_method(program, 4);
	final = run_method(program, 3);
	zero_add_after = run_method(program, 5);
	printf("ATOMIC_RESULT init=%d first=%d second=%d after_add=%d zero_before=%d old_sub=%d final=%d zero_after=%d\n",
		init, first, second, after_add, zero_add_before, old_sub,
		final, zero_add_after);
	close(program);
	close(map);
	if (init || first != 11 || second != 12 || after_add != 13 ||
	    zero_add_before != 13 || old_sub != 13 || final != 12 ||
	    zero_add_after != 12)
		return 1;
	puts("ATOMIC_RMW_PASS");
	return 0;
}
