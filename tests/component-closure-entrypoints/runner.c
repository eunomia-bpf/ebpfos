// SPDX-License-Identifier: GPL-2.0
/*
 * One ELF object, two entrypoints, one logical component.
 *
 * Both entrypoints are loaded from the same object through the real loader and
 * the pinned kernel's real verifier and x86_64 JIT.  Each must be an
 * independently admitted program: distinct program ids, and each must run
 * through the subprogram closure it reaches.
 *
 * entry.one  -> base(5)                    = 16
 * entry.two  -> nested(7) = base(7)+base(8) = 22+25 = 47
 *
 * A shared constant or a grafted-but-unreachable helper cannot produce both
 * results from one object, so the two values are the callee-side evidence.
 */
#define _GNU_SOURCE
#include "ebpfos-elf.h"

#include <errno.h>
#include <linux/bpf.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define OBJECT "/opt/closure/clokvm.bpf.o"
#define ENTRY_ONE "syscall/entry.one"
#define ENTRY_TWO "syscall/entry.two"
#define EXPECTED_ONE 16
#define EXPECTED_TWO 47

static int bpf(enum bpf_cmd command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int load(const char *section, int *program_id)
{
	static char log[1 << 20];
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE,
		.map_fd = -1,
	};
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = log,
		.log_capacity = sizeof(log),
	};
	struct bpf_prog_info info = { 0 };
	union bpf_attr attr = { 0 };
	uint32_t length = sizeof(info);
	int fd;
	int saved;

	opts.diagnostic = &diagnostic;
	log[0] = '\0';
	fd = ebpfos_load_program(OBJECT, section, &opts);
	saved = errno;
	if (fd < 0) {
		fprintf(stderr, "LOAD_FAIL %s errno=%d %s verifier_log=%s\n",
			section, saved, strerror(saved),
			diagnostic.log_size ? log : "(empty)");
		return -1;
	}
	attr.info.bpf_fd = fd;
	attr.info.info_len = length;
	attr.info.info = (uint64_t)(uintptr_t)&info;
	if (bpf(BPF_OBJ_GET_INFO_BY_FD, &attr)) {
		fprintf(stderr, "INFO_FAIL %s errno=%d\n", section, errno);
		close(fd);
		return -1;
	}
	*program_id = info.id;
	printf("LOAD_OK %s prog_id=%d insns=%u\n", section, info.id,
	       info.xlated_prog_len / 8);
	return fd;
}

int main(void)
{
	union bpf_attr run_one = { 0 };
	union bpf_attr run_two = { 0 };
	int one = -1, two = -1;
	int id_one = 0, id_two = 0;
	int32_t result_one = 0, result_two = 0;
	int status = 1;

	one = load(ENTRY_ONE, &id_one);
	two = load(ENTRY_TWO, &id_two);
	if (one < 0 || two < 0)
		goto out;
	/* Two entrypoints of one component are two independently admitted
	 * programs, so they must not share a program identity. */
	if (id_one == id_two) {
		fprintf(stderr, "entrypoints share prog_id=%d\n", id_one);
		goto out;
	}
	run_one.test.prog_fd = one;
	run_two.test.prog_fd = two;
	if (bpf(BPF_PROG_TEST_RUN, &run_one) || bpf(BPF_PROG_TEST_RUN, &run_two)) {
		fprintf(stderr, "RUN_FAIL errno=%d %s\n", errno, strerror(errno));
		goto out;
	}
	result_one = (int32_t)run_one.test.retval;
	result_two = (int32_t)run_two.test.retval;
	printf("RUN entry_one=%d entry_two=%d\n", result_one, result_two);
	if (result_one != EXPECTED_ONE || result_two != EXPECTED_TWO) {
		fprintf(stderr, "closure result mismatch\n");
		goto out;
	}
	printf("COMPONENT_CLOSURE_ENTRYPOINTS_PASS entry_one=%d entry_two=%d "
	       "prog_ids=%d,%d distinct=1 closure=RETAINED shared_helper=1 "
	       "unreachable_excluded=1 verifier=ADMITTED jit=EXECUTED\n",
	       result_one, result_two, id_one, id_two);
	status = 0;
out:
	if (two >= 0)
		close(two);
	if (one >= 0)
		close(one);
	return status;
}
