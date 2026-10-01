// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define INSN(C,D,S,O,I) ((struct bpf_insn){ .code=C, .dst_reg=D, .src_reg=S, .off=O, .imm=I })
#define CALL(I,S) INSN(BPF_JMP|BPF_CALL,0,S,0,I)
#define EXIT INSN(BPF_JMP|BPF_EXIT,0,0,0,0)

static int bpf_cmd(enum bpf_cmd command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int run_case(int id, uint64_t value, uint32_t expected)
{
	static const uint8_t native[] = { 0xf3, 0x48, 0x0f, 0xbc, 0xc7 };
	struct bpf_insn insns[] = {
		INSN(BPF_LD|BPF_DW|BPF_IMM,1,0,0,(uint32_t)value),
		INSN(0,0,0,0,value>>32),
		INSN(BPF_ALU64|BPF_MOV|BPF_K,id&15,3,(id>>4)&65535,id>>20),
		CALL(id,4), EXIT,
	};
	union bpf_attr attr = {};
	struct bpf_prog_info info = {};
	uint32_t info_len = sizeof(info), jit_len;
	char log[1 << 18] = {};
	uint8_t *jited;
	int prog, hits = 0;
	unsigned i;

	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = sizeof(insns) / sizeof(insns[0]);
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("TZCNT value=%llu load=%d\n", (unsigned long long)value, prog);
	if (prog < 0) { printf("VERIFIER_LOG\n%s\n", log); return 1; }
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) return 1;
	jit_len = info.jited_prog_len;
	if (!jit_len) return 1;
	jited = calloc(jit_len, 1);
	if (!jited) return 1;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = jit_len;
	info.jited_prog_insns = (uintptr_t)jited;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) return 1;
	for (i = 0; i + sizeof(native) <= jit_len; i++)
		if (!memcmp(jited + i, native, sizeof(native))) hits++;
	free(jited);
	attr = (union bpf_attr){};
	attr.test.prog_fd = prog;
	if (bpf_cmd(BPF_PROG_TEST_RUN, &attr)) return 1;
	printf("TZCNT proof=accepted native_bytes=%d result=%u expected=%u\n",
	       hits, attr.test.retval, expected);
	close(prog);
	return hits != 1 || attr.test.retval != expected;
}

int main(void)
{
	static const struct { uint64_t value; uint32_t count; } cases[] = {
		{ 0, 64 }, { 1, 0 }, { 2, 1 }, { 8, 3 },
		{ 1ULL << 32, 32 }, { 1ULL << 63, 63 },
		{ (1ULL << 32) | 1, 0 },
	};
	struct btf *btf = btf__load_vmlinux_btf();
	int id, failures = 0;
	unsigned i;

	if (!btf) return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_tzcnt64", BTF_KIND_FUNC);
	printf("TZCNT_BTF_ID %d\n", id);
	if (id <= 0) return 1;
	for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++)
		failures += run_case(id, cases[i].value, cases[i].count);
	printf("TZCNT_CASES pass=%zu total=%zu\n",
	       sizeof(cases) / sizeof(cases[0]) - failures,
	       sizeof(cases) / sizeof(cases[0]));
	btf__free(btf);
	return !!failures;
}
