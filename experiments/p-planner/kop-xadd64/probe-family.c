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

struct case_spec {
	const char *name;
	int op;
	uint64_t before, value, expected, old, after;
	uint8_t native[12];
	size_t native_len;
};

static int bpf_cmd(enum bpf_cmd cmd, union bpf_attr *attr)
{
	return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

static int run_case(int map, int id, const struct case_spec *test, int bits)
{
	struct bpf_insn insns[17];
	union bpf_attr attr = {};
	struct bpf_prog_info info = {};
	uint32_t key = 0, info_len = sizeof(info), jit_len;
	uint64_t after = 0, payload = ((uint64_t)id << 8) | test->op;
	uint8_t *jited;
	char log[1 << 18] = {};
	int prog, n = 0, i, hits = 0;

	if (bpf_map_update_elem(map, &key, &test->before, BPF_ANY)) return 1;
	insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = ADDI(2,-4);
	insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = INSN(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,6,0);
	insns[n++] = MOV(1,0);
	insns[n++] = MOVI(2,test->value);
	insns[n++] = MOVI(3,test->expected);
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
	printf("CASE%d %s load=%d errno=%d\n", bits, test->name, prog, errno);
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
	if (bpf_map_lookup_elem(map, &key, &after)) return 1;
	printf("CASE%d %s proof=accepted native_bytes=%d old=%u after=%llu\n",
	       bits, test->name, hits, attr.test.retval, (unsigned long long)after);
	close(prog);
	return !(hits == 1 && attr.test.retval == test->old && after == test->after);
}

static int run_stack_barrier(int id)
{
	const uint8_t native[] = { 0x89, 0xf0, 0xf0, 0x0f, 0xc1, 0x07 };
	uint64_t payload = ((uint64_t)id << 8) | 3;
	struct bpf_insn insns[] = {
		INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0),
		MOV(1,10), ADDI(1,-4), MOVI(2,0), MOVI(3,0),
		INSN(BPF_ALU64|BPF_MOV|BPF_K,payload&15,3,
		     (payload>>4)&65535,payload>>20),
		CALL(id,4), EXIT,
	};
	union bpf_attr attr = {};
	struct bpf_prog_info info = {};
	uint32_t info_len = sizeof(info), jit_len;
	char log[1 << 18] = {};
	uint8_t *jited;
	int prog, i, hits = 0;

	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = sizeof(insns) / sizeof(insns[0]);
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("STACK_BARRIER load=%d errno=%d\n", prog, errno);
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
	for (i = 0; i + (int)sizeof(native) <= (int)jit_len; i++)
		if (!memcmp(jited + i, native, sizeof(native))) hits++;
	free(jited);
	attr = (union bpf_attr){};
	attr.test.prog_fd = prog;
	if (bpf_cmd(BPF_PROG_TEST_RUN, &attr)) return 1;
	printf("STACK_BARRIER proof=accepted native_bytes=%d old=%u\n",
	       hits, attr.test.retval);
	close(prog);
	return !(hits == 1 && attr.test.retval == 0);
}

int main(void)
{
	struct btf *btf = btf__load_vmlinux_btf();
	uint32_t key = 0;
	uint64_t zero = 0;
	int id, id32, map, map32, failures = 0;
	static const struct case_spec cases[] = {
		{ "xchg", 1, 10, 20, 0, 10, 20,
		  { 0x48, 0x89, 0xf0, 0x48, 0x87, 0x07 }, 6 },
		{ "cmpxchg_success", 2, 20, 30, 20, 20, 30,
		  { 0x48, 0x89, 0xd0, 0xf0, 0x48, 0x0f, 0xb1, 0x37 }, 8 },
		{ "cmpxchg_fail", 2, 30, 40, 99, 30, 30,
		  { 0x48, 0x89, 0xd0, 0xf0, 0x48, 0x0f, 0xb1, 0x37 }, 8 },
		{ "add", 3, 30, 5, 0, 30, 35,
		  { 0x48, 0x89, 0xf0, 0xf0, 0x48, 0x0f, 0xc1, 0x07 }, 8 },
		{ "subtract_via_add", 3, 35, (uint64_t)-5, 0, 35, 30,
		  { 0x48, 0x89, 0xf0, 0xf0, 0x48, 0x0f, 0xc1, 0x07 }, 8 },
		{ "inc", 4, 35, 0, 0, 35, 36,
		  { 0x48, 0xc7, 0xc0, 0x01, 0, 0, 0, 0xf0, 0x48, 0x0f, 0xc1, 0x07 }, 12 },
		{ "dec", 5, 36, 0, 0, 36, 35,
		  { 0x48, 0xc7, 0xc0, 0xff, 0xff, 0xff, 0xff, 0xf0, 0x48, 0x0f, 0xc1, 0x07 }, 12 },
		{ "and", 6, 255, 15, 0, 0, 15,
		  { 0xf0, 0x48, 0x21, 0x37, 0x31, 0xc0 }, 6 },
		{ "or", 7, 16, 5, 0, 0, 21,
		  { 0xf0, 0x48, 0x09, 0x37, 0x31, 0xc0 }, 6 },
	};
	static const struct case_spec cases32[] = {
		{ "xchg", 1, 10, 20, 0, 10, 20,
		  { 0x89, 0xf0, 0x87, 0x07 }, 4 },
		{ "cmpxchg_success", 2, 20, 30, 20, 20, 30,
		  { 0x89, 0xd0, 0xf0, 0x0f, 0xb1, 0x37 }, 6 },
		{ "cmpxchg_fail", 2, 30, 40, 99, 30, 30,
		  { 0x89, 0xd0, 0xf0, 0x0f, 0xb1, 0x37 }, 6 },
		{ "add", 3, 30, 5, 0, 30, 35,
		  { 0x89, 0xf0, 0xf0, 0x0f, 0xc1, 0x07 }, 6 },
		{ "subtract_via_add", 3, 35, (uint64_t)-5, 0, 35, 30,
		  { 0x89, 0xf0, 0xf0, 0x0f, 0xc1, 0x07 }, 6 },
		{ "inc", 4, 35, 0, 0, 35, 36,
		  { 0xb8, 1, 0, 0, 0, 0xf0, 0x0f, 0xc1, 0x07 }, 9 },
		{ "dec", 5, 36, 0, 0, 36, 35,
		  { 0xb8, 0xff, 0xff, 0xff, 0xff, 0xf0, 0x0f, 0xc1, 0x07 }, 9 },
		{ "and", 6, 255, 15, 0, 0, 15,
		  { 0xf0, 0x21, 0x37, 0x31, 0xc0 }, 5 },
		{ "or", 7, 16, 5, 0, 0, 21,
		  { 0xf0, 0x09, 0x37, 0x31, 0xc0 }, 5 },
	};
	size_t i;

	if (!btf) return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_atomic64", BTF_KIND_FUNC);
	printf("ATOMIC64_BTF_ID %d\n", id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_family", sizeof(key),
			     sizeof(zero), 1, NULL);
	if (map < 0) return 1;
	for (i = 0; i < sizeof(cases)/sizeof(cases[0]); i++)
		failures += run_case(map, id, &cases[i], 64);
	printf("ATOMIC64_CASES pass=%zu total=%zu\n",
	       sizeof(cases)/sizeof(cases[0]) - failures,
	       sizeof(cases)/sizeof(cases[0]));
	id32 = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_atomic32", BTF_KIND_FUNC);
	printf("ATOMIC32_BTF_ID %d\n", id32);
	if (id32 <= 0) return 1;
	map32 = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_family32", sizeof(key),
			       sizeof(uint32_t), 1, NULL);
	if (map32 < 0) return 1;
	for (i = 0; i < sizeof(cases32)/sizeof(cases32[0]); i++)
		failures += run_case(map32, id32, &cases32[i], 32);
	printf("ATOMIC32_CASES pass=%zu total=%zu\n",
	       sizeof(cases32)/sizeof(cases32[0]) - failures,
	       sizeof(cases32)/sizeof(cases32[0]));
	failures += run_stack_barrier(id32);
	return !!failures;
}
