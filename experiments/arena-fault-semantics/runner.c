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
		printf("ARENA_FAULT_RUN_FAIL method=%u errno=%d\n", method, errno);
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
	int map, program, read_empty, write_empty, after_alloc, after_write;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map = bpf_call(BPF_MAP_CREATE, &attr);
	if (map < 0) {
		printf("ARENA_FAULT_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/fault/provider.bpf.o",
		"syscall/arena_fault_probe", &opts);
	if (program < 0) {
		printf("ARENA_FAULT_LOAD_FAIL errno=%d\n", errno);
		close(map);
		return 1;
	}
	read_empty = run_method(program, 1);
	write_empty = run_method(program, 2);
	after_alloc = run_method(program, 3);
	after_write = run_method(program, 4);
	printf("ARENA_FAULT_RESULT read_empty=%d write_then_read_empty=%d after_alloc=%d after_write=%d\n",
		read_empty, write_empty, after_alloc, after_write);
	close(program);
	close(map);
	if (read_empty || write_empty || after_alloc || after_write != 41)
		return 1;
	puts("ARENA_FAULT_SEMANTICS_PASS");
	return 0;
}
