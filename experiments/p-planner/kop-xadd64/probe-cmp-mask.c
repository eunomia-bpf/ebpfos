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
#define EXIT INSN(BPF_JMP|BPF_EXIT,0,0,0,0)

static int bpf_cmd(enum bpf_cmd command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int run_case(int id, int width, uint64_t left, uint64_t right, int upper)
{
	static const uint8_t native32[] = { 0x39, 0xfe, 0x48, 0x19, 0xc0 };
	static const uint8_t native64[] = { 0x48, 0x39, 0xfe, 0x48, 0x19, 0xc0 };
	const uint8_t *native = width == 32 ? native32 : native64;
	size_t native_len = width == 32 ? sizeof(native32) : sizeof(native64);
	uint64_t payload = ((uint64_t)id << 8) | (width == 32 ? 1 : 2);
	struct bpf_insn insns[] = {
		INSN(BPF_LD|BPF_DW|BPF_IMM,1,0,0,(uint32_t)left),
		INSN(0,0,0,0,left >> 32),
		INSN(BPF_LD|BPF_DW|BPF_IMM,2,0,0,(uint32_t)right),
		INSN(0,0,0,0,right >> 32),
		INSN(BPF_ALU64|BPF_MOV|BPF_K,payload & 15,3,
		     (payload >> 4) & 65535,payload >> 20),
		INSN(BPF_JMP|BPF_CALL,0,4,0,id),
		INSN(BPF_ALU64|BPF_RSH|BPF_K,0,0,0,upper ? 32 : 0), EXIT,
	};
	union bpf_attr attr = {};
	struct bpf_prog_info info = {};
	uint32_t info_len = sizeof(info), jit_len;
	char log[1 << 16] = {};
	uint8_t *jited;
	uint32_t expect = (width == 32 ? (uint32_t)right < (uint32_t)left :
			     right < left) ? UINT32_MAX : 0;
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
	if (prog < 0) { printf("CMP_MASK_VERIFIER_LOG\n%s\n", log); return 1; }
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len))
		return 1;
	jit_len = info.jited_prog_len;
	if (!jit_len)
		return 1;
	jited = calloc(jit_len, 1);
	if (!jited)
		return 1;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = jit_len;
	info.jited_prog_insns = (uintptr_t)jited;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len))
		return 1;
	for (i = 0; i + native_len <= jit_len; i++)
		if (!memcmp(jited + i, native, native_len))
			hits++;
	free(jited);
	attr = (union bpf_attr){};
	attr.test.prog_fd = prog;
	if (bpf_cmd(BPF_PROG_TEST_RUN, &attr))
		return 1;
	printf("CMP_MASK width=%d left=%llu right=%llu upper=%d proof=accepted native_bytes=%d result=%u expected=%u\n",
	       width, (unsigned long long)left, (unsigned long long)right,
	       upper, hits, attr.test.retval, expect);
	close(prog);
	return hits != 1 || attr.test.retval != expect;
}

int main(void)
{
	static const struct {
		int width;
		uint64_t left, right;
	} cases[] = {
		{ 32, 0, 0 }, { 32, 1, 0 },
		{ 32, 0, UINT32_MAX }, { 32, UINT32_MAX, 1 },
		{ 64, 0, 0 }, { 64, 1, 0 },
		{ 64, 0x100000000ULL, UINT32_MAX },
		{ 64, 0x8000000000000000ULL, 0x7fffffffffffffffULL },
		{ 64, 0, UINT64_MAX },
	};
	struct btf *btf = btf__load_vmlinux_btf();
	int id, failures = 0;
	unsigned i;

	if (!btf)
		return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_cmp_mask", BTF_KIND_FUNC);
	printf("CMP_MASK_BTF_ID %d\n", id);
	if (id <= 0)
		return 1;
	for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
		failures += run_case(id, cases[i].width, cases[i].left,
				     cases[i].right, 0);
		failures += run_case(id, cases[i].width, cases[i].left,
				     cases[i].right, 1);
	}
	btf__free(btf);
	return failures != 0;
}
