// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define INSN(C,D,S,O,I) ((struct bpf_insn){ .code=C, .dst_reg=D, .src_reg=S, .off=O, .imm=I })

static int bpf_cmd(enum bpf_cmd cmd, union bpf_attr *attr)
{
	return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

int main(void)
{
	struct btf *btf = btf__load_vmlinux_btf();
	struct bpf_insn insns[3];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	uint32_t info_len = sizeof(info), len;
	uint8_t native[] = { 0x31, 0xc0 }, *jit;
	char log[1 << 18] = {};
	int id, prog, hits = 0;

	if (!btf) return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_compiler_barrier", BTF_KIND_FUNC);
	printf("BARRIER_BTF_ID %d\n", id);
	if (id <= 0) return 1;
	insns[0] = INSN(BPF_ALU64|BPF_MOV|BPF_K, id&15, 3,
			 (id>>4)&65535, id>>20);
	insns[1] = INSN(BPF_JMP|BPF_CALL, 0, 4, 0, id);
	insns[2] = INSN(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = 3;
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("BARRIER_CASE load=%d errno=%d\n", prog, errno);
	if (prog < 0) { printf("VERIFIER_LOG\n%s\n", log); return 1; }
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) return 1;
	len = info.jited_prog_len;
	if (!len) return 1;
	jit = calloc(len, 1);
	if (!jit) return 1;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = len;
	info.jited_prog_insns = (uintptr_t)jit;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) return 1;
	for (uint32_t i = 0; i + sizeof(native) <= len; i++)
		if (!memcmp(jit + i, native, sizeof(native))) hits++;
	free(jit);
	attr = (union bpf_attr){};
	attr.test.prog_fd = prog;
	if (bpf_cmd(BPF_PROG_TEST_RUN, &attr)) return 1;
	printf("BARRIER_CASE proof=accepted native_bytes=%d result=%u\n",
	       hits, attr.test.retval);
	close(prog);
	return !(hits >= 1 && attr.test.retval == 0);
}
