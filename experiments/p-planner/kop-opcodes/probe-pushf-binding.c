// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int bpf_cmd(enum bpf_cmd cmd, union bpf_attr *attr)
{
	return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

static unsigned long native_flags(void)
{
	unsigned long flags;

	__asm__ __volatile__("pushfq; popq %0" : "=r"(flags));
	return flags;
}

int main(void)
{
	static const unsigned char native[] = {0x9c, 0x58};
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	char log[1 << 20] = {};
	unsigned char *insns = NULL, *jit = NULL;
	uint32_t info_len = sizeof(info), jit_len;
	size_t len;
	FILE *file;
	int prog, hits = 0;

	file = fopen("/bin/guest-valid.text", "rb");
	if (!file || fseek(file, 0, SEEK_END)) return 1;
	len = ftell(file);
	if (!len || len % sizeof(struct bpf_insn) || fseek(file, 0, SEEK_SET)) return 1;
	insns = malloc(len);
	if (!insns || fread(insns, 1, len, file) != len) return 1;
	fclose(file);
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = len / sizeof(struct bpf_insn);
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("PUSHF_BINDING_LOAD=%d errno=%d\nVERIFIER_BEGIN\n%s\nVERIFIER_END\n",
	       prog, errno, log);
	if (prog < 0) return 1;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len) || !info.jited_prog_len)
		return 1;
	jit_len = info.jited_prog_len;
	jit = calloc(jit_len, 1);
	if (!jit) return 1;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = jit_len;
	info.jited_prog_insns = (uintptr_t)jit;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) return 1;
	for (uint32_t i = 0; i + sizeof(native) <= jit_len; ++i)
		if (!memcmp(jit + i, native, sizeof(native))) ++hits;
	printf("PUSHF_BINDING_JIT_NATIVE_HITS=%d\n", hits);
	if (hits != 1) return 1;
	for (int cpu = 0; cpu < 4; ++cpu) {
		cpu_set_t set;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set)) return 1;
		for (int round = 0; round < 16; ++round) {
			unsigned long flags = native_flags();
			int rc;

			attr = (union bpf_attr){};
			attr.test.prog_fd = prog;
			rc = bpf_cmd(BPF_PROG_TEST_RUN, &attr);
			if (rc || !(attr.test.retval & 2) ||
			    ((attr.test.retval ^ flags) & (1U << 9))) {
				printf("PUSHF_BINDING_FAIL cpu=%d round=%d rc=%d errno=%d retval=%u native=%lu\n",
				       cpu, round, rc, errno, attr.test.retval, flags);
				return 1;
			}
		}
		printf("PUSHF_BINDING_CPU_PASS=%d rounds=16\n", cpu);
	}
	close(prog);
	free(jit);
	free(insns);
	return 0;
}
