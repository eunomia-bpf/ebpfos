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
		printf("KFIFO_POINTER_RUN_FAIL method=%u errno=%d\n", method, errno);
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
	int map, program, init, after;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map = bpf_call(BPF_MAP_CREATE, &attr);
	if (map < 0) {
		printf("KFIFO_POINTER_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/kfifo/pointer.bpf.o",
		"syscall/kfifo_pointer_probe", &opts);
	if (program < 0) {
		printf("KFIFO_POINTER_LOAD_REJECT errno=%d\n", errno);
		close(map);
		return 0;
	}
	init = run_method(program, 1);
	after = run_method(program, 2);
	printf("KFIFO_POINTER_RESULT init=%d after=%d\n", init, after);
	close(program);
	close(map);
	if (init || after != 3)
		return 1;
	puts("KFIFO_POINTER_EXEC_PASS");
	return 0;
}
