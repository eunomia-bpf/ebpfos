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

static int run_method(int program, uint32_t method)
{
	union bpf_attr attr = {};

	attr.test.prog_fd = program;
	attr.test.ctx_in = (uintptr_t)&method;
	attr.test.ctx_size_in = sizeof(method);
	if (bpf_call(BPF_PROG_TEST_RUN, &attr)) {
		printf("ARENA_RESERVE_RUN_FAIL method=%u errno=%d\n", method, errno);
		return -1;
	}
	return attr.test.retval;
}

int main(void)
{
	struct ebpfos_kfunc_relocation kfuncs[] = {
		{ "bpf_arena_alloc_pages", ARENA_ALLOC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
		{ "bpf_arena_reserve_pages", ARENA_RESERVE_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
	};
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "arena",
		.kfuncs = kfuncs,
		.kfunc_count = 2,
	};
	union bpf_attr attr = {};
	int map, program, reserve, read, write, alloc_guard, alloc_first;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 2;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map = bpf_call(BPF_MAP_CREATE, &attr);
	if (map < 0) {
		printf("ARENA_RESERVE_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/reserve/provider.bpf.o",
		"syscall/reserved_guard", &opts);
	if (program < 0) {
		printf("ARENA_RESERVE_LOAD_FAIL errno=%d\n", errno);
		close(map);
		return 1;
	}
	reserve = run_method(program, 1);
	read = run_method(program, 2);
	write = run_method(program, 3);
	alloc_guard = run_method(program, 4);
	alloc_first = run_method(program, 5);
	printf("ARENA_RESERVE_RESULT reserve=%d guard_read=%d guard_write_then_read=%d alloc_guard=%d alloc_first=%d\n",
		reserve, read, write, alloc_guard, alloc_first);
	close(program);
	close(map);
	if (reserve || read || write || alloc_guard || alloc_first != 41)
		return 1;
	puts("ARENA_RESERVE_PASS");
	return 0;
}
