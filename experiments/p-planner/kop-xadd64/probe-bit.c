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
#define MOV(D,S) INSN(BPF_ALU64|BPF_MOV|BPF_X,D,S,0,0)
#define MOVI(D,I) INSN(BPF_ALU64|BPF_MOV|BPF_K,D,0,0,I)
#define ADDI(D,I) INSN(BPF_ALU64|BPF_ADD|BPF_K,D,0,0,I)
#define CALL(I,S) INSN(BPF_JMP|BPF_CALL,0,S,0,I)
#define EXIT INSN(BPF_JMP|BPF_EXIT,0,0,0,0)

struct bit_case {
	const char *name;
	int op, index, old;
	uint64_t before[2], after[2];
	uint8_t native[15];
	size_t native_len;
};

static int bpf_cmd(enum bpf_cmd cmd, union bpf_attr *attr)
{
	return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

static int run_case(int map, int id, const struct bit_case *test)
{
	struct bpf_insn insns[16];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	uint32_t key = 0, info_len = sizeof(info), jit_len;
	uint64_t after[2] = {}, payload = ((uint64_t)id << 8) | test->op;
	uint8_t *jited;
	char log[1 << 18] = {};
	int prog, n = 0, i, hits = 0;

	if (bpf_map_update_elem(map, &key, test->before, BPF_ANY)) return 1;
	insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = ADDI(2,-4);
	insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = INSN(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,5,0);
	insns[n++] = MOV(1,0);
	insns[n++] = MOVI(2,test->index);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,payload&15,3,
			       (payload>>4)&65535,payload>>20);
	insns[n++] = CALL(id,4);
	insns[n++] = EXIT;
	insns[n++] = MOVI(0,0);
	insns[n++] = EXIT;
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = n;
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("BIT_CASE %s load=%d errno=%d\n", test->name, prog, errno);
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
	for (i = 0; i + (int)test->native_len <= (int)jit_len; i++)
		if (!memcmp(jited + i, test->native, test->native_len)) hits++;
	free(jited);
	attr = (union bpf_attr){};
	attr.test.prog_fd = prog;
	if (bpf_cmd(BPF_PROG_TEST_RUN, &attr)) return 1;
	if (bpf_map_lookup_elem(map, &key, after)) return 1;
	printf("BIT_CASE %s proof=accepted native_bytes=%d old=%u after=%llx,%llx\n",
	       test->name, hits, attr.test.retval,
	       (unsigned long long)after[0], (unsigned long long)after[1]);
	close(prog);
	return !(hits == 1 && attr.test.retval == (uint32_t)test->old &&
		  !memcmp(after, test->after, sizeof(after)));
}

int main(void)
{
	struct btf *btf = btf__load_vmlinux_btf();
	int id, map, failures = 0;
	uint32_t key = 0;
	static const struct bit_case cases[] = {
		{ "test3", 1, 3, 1, { 8, 0 }, { 8, 0 },
		  { 0x48, 0x0f, 0xa3, 0x37, 0x0f, 0x92, 0xc0, 0x0f, 0xb6, 0xc0,
		    0x31, 0xd2, 0x31, 0xc9 }, 14 },
		{ "set67", 2, 67, 0, { 8, 0 }, { 8, 8 },
		  { 0xf0, 0x48, 0x0f, 0xab, 0x37, 0x0f, 0x92, 0xc0, 0x0f, 0xb6, 0xc0,
		    0x31, 0xd2, 0x31, 0xc9 }, 15 },
		{ "test67", 1, 67, 1, { 8, 8 }, { 8, 8 },
		  { 0x48, 0x0f, 0xa3, 0x37, 0x0f, 0x92, 0xc0, 0x0f, 0xb6, 0xc0,
		    0x31, 0xd2, 0x31, 0xc9 }, 14 },
		{ "reset67_nolock", 4, 67, 0, { 8, 8 }, { 8, 0 },
		  { 0x48, 0x0f, 0xb3, 0x37, 0x31, 0xc0, 0x31, 0xd2, 0x31, 0xc9 }, 10 },
		{ "set67_nolock", 5, 67, 0, { 8, 0 }, { 8, 8 },
		  { 0x48, 0x0f, 0xab, 0x37, 0x31, 0xc0, 0x31, 0xd2, 0x31, 0xc9 }, 10 },
		{ "reset3", 3, 3, 1, { 8, 8 }, { 0, 8 },
		  { 0xf0, 0x48, 0x0f, 0xb3, 0x37, 0x0f, 0x92, 0xc0, 0x0f, 0xb6, 0xc0,
		    0x31, 0xd2, 0x31, 0xc9 }, 15 },
	};
	size_t i;

	if (!btf) return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_bit64", BTF_KIND_FUNC);
	printf("BIT64_BTF_ID %d\n", id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_bit64", sizeof(key),
			     2 * sizeof(uint64_t), 1, NULL);
	if (map < 0) return 1;
	for (i = 0; i < sizeof(cases)/sizeof(cases[0]); i++)
		failures += run_case(map, id, &cases[i]);
	printf("BIT64_CASES pass=%zu total=%zu\n",
	       sizeof(cases)/sizeof(cases[0]) - failures,
	       sizeof(cases)/sizeof(cases[0]));
	return !!failures;
}
