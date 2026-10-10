// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

static int test_run(int fd)
{
	union bpf_attr attr = {};

	attr.test.prog_fd = fd;
	return syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr));
}

int main(void)
{
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = "shared_state",
	};
	uint32_t key = 0;
	uint64_t initial = 10, observed = 0;
	int map, first, second, second_errno;

	map = ebpfos_create_array_map(4, 8, 1, 0);
	if (map < 0 || ebpfos_map_update(map, &key, &initial, BPF_ANY)) {
		printf("SHARED_STATE_SETUP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	first = ebpfos_load_program("/opt/shared/provider.bpf.o",
		"syscall/method_a", &opts);
	if (first < 0) {
		printf("SHARED_STATE_FIRST_LOAD_FAIL errno=%d\n", errno);
		return 1;
	}
	second = ebpfos_load_program("/opt/shared/provider.bpf.o",
		"syscall/method_b", &opts);
	second_errno = second < 0 ? errno : 0;
	if (test_run(first) || ebpfos_map_lookup(map, &key, &observed)) {
		printf("SHARED_STATE_FIRST_RUN_FAIL errno=%d\n", errno);
		return 1;
	}
	printf("SHARED_STATE_RESULT first_load=pass first_run_value=%llu second_load=%s second_errno=%d\n",
		(unsigned long long)observed, second < 0 ? "reject" : "pass",
		second_errno);
	if (second >= 0)
		close(second);
	close(first);
	close(map);
	if (observed != 11 || second >= 0 || second_errno != EBUSY)
		return 1;

	map = ebpfos_create_array_map(4, 8, 1, 0);
	if (map < 0 || ebpfos_map_update(map, &key, &initial, BPF_ANY)) {
		printf("SHARED_STATE_CONTROL_SETUP_FAIL errno=%d\n", errno);
		return 1;
	}
	opts.map_fd = map;
	opts.prog_flags = BPF_F_SLEEPABLE;
	first = ebpfos_load_program("/opt/shared/provider.bpf.o",
		"syscall/method_a", &opts);
	second = ebpfos_load_program("/opt/shared/provider.bpf.o",
		"syscall/method_b", &opts);
	if (first < 0 || second < 0 || test_run(first) || test_run(second) ||
	    ebpfos_map_lookup(map, &key, &observed)) {
		printf("SHARED_STATE_CONTROL_FAIL errno=%d first=%d second=%d\n",
			errno, first, second);
		return 1;
	}
	printf("SHARED_STATE_CONTROL ordinary_programs=2 shared_value=%llu\n",
		(unsigned long long)observed);
	close(second);
	close(first);
	close(map);
	return observed == 13 ? 0 : 1;
}
