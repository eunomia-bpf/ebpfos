// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/bpf.h>
#include <stdbool.h>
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

static int run_case(int id, uint32_t value, bool valid_pointer)
{
	static const uint8_t native[] = { 0x8b, 0x07 };
	struct bpf_insn insns[] = {
		INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,value),
		INSN(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0),
		INSN(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,valid_pointer ? -4 : -516),
		INSN(BPF_ALU64|BPF_MOV|BPF_K,id&15,3,(id>>4)&65535,id>>20),
		CALL(id,4), EXIT,
	};
	union bpf_attr attr = {};
	struct bpf_prog_info info = {};
	uint32_t info_len = sizeof(info), jit_len;
	char log[1 << 16] = {};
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
	printf("LOAD32 value=%u valid_pointer=%d load=%d\n", value, valid_pointer, prog);
	if (!valid_pointer) {
		if (prog >= 0) { close(prog); return 1; }
		printf("VERIFIER_LOG\n%s\n", log);
		printf("LOAD32 out_of_bounds=verifier-rejected\n");
		return 0;
	}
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
	printf("LOAD32 proof=accepted native_bytes=%d result=%u expected=%u\n",
	       hits, attr.test.retval, value);
	close(prog);
	return hits != 1 || attr.test.retval != value;
}

int main(void)
{
	static const uint32_t cases[] = { 0, 1, 0x89abcdef, 0xffffffff };
	struct btf *btf = btf__load_vmlinux_btf();
	int id, failures = 0;
	unsigned i;

	if (!btf) return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_load32", BTF_KIND_FUNC);
	printf("LOAD32_BTF_ID %d\n", id);
	if (id <= 0) return 1;
	for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++)
		failures += run_case(id, cases[i], true);
	failures += run_case(id, 0, false);
	printf("LOAD32_CASES pass=%zu total=%zu\n",
	       sizeof(cases) / sizeof(cases[0]) + 1 - failures,
	       sizeof(cases) / sizeof(cases[0]) + 1);
	btf__free(btf);
	return !!failures;
}
