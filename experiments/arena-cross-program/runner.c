// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ARENA_BASE (UINT64_C(1) << 44)

static int bpf_call(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int make_arena(void)
{
	union bpf_attr attr = {};

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	return bpf_call(BPF_MAP_CREATE, &attr);
}

static int run_program(int fd, uint32_t *method)
{
	union bpf_attr attr = {};

	attr.test.prog_fd = fd;
	if (method) {
		attr.test.ctx_in = (uintptr_t)method;
		attr.test.ctx_size_in = sizeof(*method);
	}
	if (bpf_call(BPF_PROG_TEST_RUN, &attr))
		return -1;
	return attr.test.retval;
}

static int run_pair(int component)
{
	struct ebpfos_kfunc_relocation alloc = {
		"bpf_arena_alloc_pages", ARENA_ALLOC_BTF_ID,
		EBPFOS_BPF_RELOC_KFUNC,
	};
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE |
			(component ? EBPFOS_BPF_F_COMPONENT : 0),
		.map_symbol = "arena",
		.kfuncs = &alloc,
		.kfunc_count = 1,
	};
	int map, writer, reader, reader_errno, write_result, read_result = -2;

	map = make_arena();
	if (map < 0) {
		printf("ARENA_PAIR_MAP_FAIL component=%d errno=%d\n", component, errno);
		return 1;
	}
	opts.map_fd = map;
	writer = ebpfos_load_program("/opt/arena/provider.bpf.o",
		"syscall/arena_writer", &opts);
	if (writer < 0) {
		printf("ARENA_PAIR_WRITER_LOAD_FAIL component=%d errno=%d\n",
			component, errno);
		return 1;
	}
	opts.kfuncs = NULL;
	opts.kfunc_count = 0;
	reader = ebpfos_load_program("/opt/arena/provider.bpf.o",
		"syscall/arena_reader", &opts);
	reader_errno = reader < 0 ? errno : 0;
	write_result = run_program(writer, NULL);
	if (reader >= 0)
		read_result = run_program(reader, NULL);
	printf("ARENA_PAIR_RESULT component=%d writer=%d reader_fd=%d reader_errno=%d reader=%d\n",
		component, write_result, reader, reader_errno, read_result);
	if (reader >= 0)
		close(reader);
	close(writer);
	close(map);
	return component ?
		(write_result != 0 || reader >= 0 || reader_errno != EBUSY) :
		(write_result != 0 || reader < 0 || read_result != 0);
}

static int run_multiplexed(void)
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
	uint32_t method = 1;
	int map, program, first, second;

	map = make_arena();
	if (map < 0)
		return 1;
	opts.map_fd = map;
	program = ebpfos_load_program("/opt/arena/provider.bpf.o",
		"syscall/arena_multiplexed", &opts);
	if (program < 0) {
		printf("ARENA_MUX_LOAD_FAIL errno=%d\n", errno);
		return 1;
	}
	first = run_program(program, &method);
	method = 2;
	second = run_program(program, &method);
	printf("ARENA_MUX_RESULT first=%d second=%d\n", first, second);
	close(program);
	close(map);
	return first || second;
}

static int run_handoff(void)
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
	int map, writer, reader, write_result, read_result = -2;
	int immediate_errno = 0, delayed_errno = 0;

	map = make_arena();
	if (map < 0) {
		printf("ARENA_HANDOFF_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	writer = ebpfos_load_program("/opt/arena/provider.bpf.o",
		"syscall/arena_writer", &opts);
	if (writer < 0) {
		printf("ARENA_HANDOFF_WRITER_LOAD_FAIL errno=%d\n", errno);
		close(map);
		return 1;
	}
	write_result = run_program(writer, NULL);
	close(writer);
	opts.kfuncs = NULL;
	opts.kfunc_count = 0;
	reader = ebpfos_load_program("/opt/arena/provider.bpf.o",
		"syscall/arena_reader", &opts);
	if (reader < 0) {
		immediate_errno = errno;
		sleep(1);
		reader = ebpfos_load_program("/opt/arena/provider.bpf.o",
			"syscall/arena_reader", &opts);
		if (reader < 0)
			delayed_errno = errno;
	}
	if (reader >= 0) {
		read_result = run_program(reader, NULL);
		close(reader);
	}
	printf("ARENA_HANDOFF_RESULT writer=%d immediate_errno=%d delayed_errno=%d reader=%d\n",
		write_result, immediate_errno, delayed_errno, read_result);
	close(map);
	return write_result != 0 || (reader < 0 && delayed_errno != EBUSY) ||
		(reader >= 0 && read_result != 0);
}

static int run_mmap_lease(void)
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
	void *mapping, *after;
	int map, denied, writer, denied_errno, after_errno = 0;
	int write_result = -2;

	map = make_arena();
	if (map < 0) {
		printf("ARENA_MMAP_MAP_FAIL errno=%d\n", errno);
		return 1;
	}
	mapping = mmap((void *)ARENA_BASE, 4096, PROT_READ | PROT_WRITE,
		MAP_SHARED | MAP_FIXED_NOREPLACE, map, 0);
	if (mapping == MAP_FAILED) {
		printf("ARENA_MMAP_BEFORE_FAIL errno=%d\n", errno);
		close(map);
		return 1;
	}
	opts.map_fd = map;
	denied = ebpfos_load_program("/opt/arena/provider.bpf.o",
		"syscall/arena_writer", &opts);
	denied_errno = denied < 0 ? errno : 0;
	if (denied >= 0)
		close(denied);
	munmap(mapping, 4096);
	writer = ebpfos_load_program("/opt/arena/provider.bpf.o",
		"syscall/arena_writer", &opts);
	if (writer >= 0)
		write_result = run_program(writer, NULL);
	after = mmap((void *)ARENA_BASE, 4096, PROT_READ,
		MAP_SHARED | MAP_FIXED_NOREPLACE, map, 0);
	if (after == MAP_FAILED)
		after_errno = errno;
	else
		munmap(after, 4096);
	printf("ARENA_MMAP_RESULT before=ok load_with_mapping_errno=%d writer_after_unmap=%d mmap_with_component_errno=%d\n",
		denied_errno, write_result, after_errno);
	if (writer >= 0)
		close(writer);
	close(map);
	return denied_errno != EBUSY || write_result != 0 ||
		after_errno != EBUSY;
}

int main(void)
{
	if (run_pair(0) || run_pair(1) || run_multiplexed() ||
	    run_handoff() || run_mmap_lease())
		return 1;
	puts("ARENA_CROSS_PROGRAM_PASS");
	return 0;
}
