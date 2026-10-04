// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define I(C,D,S,O,V) ((struct bpf_insn){ .code=C, .dst_reg=D, .src_reg=S, .off=O, .imm=V })
#define MOV(D,S) I(BPF_ALU64|BPF_MOV|BPF_X,D,S,0,0)
#define MOVI(D,V) I(BPF_ALU64|BPF_MOV|BPF_K,D,0,0,V)
#define CALL(V,S) I(BPF_JMP|BPF_CALL,0,S,0,V)
#define EXIT I(BPF_JMP|BPF_EXIT,0,0,0,0)

struct result {
	uint64_t value;
	uint8_t success;
	uint8_t pad[7];
};

static int bpf_cmd(enum bpf_cmd cmd, union bpf_attr *attr)
{
	return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

static int load_probe(int id, int map, int bad_pointer, char *log, size_t log_size)
{
	struct bpf_insn insns[18];
	union bpf_attr attr = {};
	int n = 0;

	insns[n++] = I(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = I(BPF_ALU64|BPF_ADD|BPF_K,2,0,0,-4);
	insns[n++] = I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = I(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = I(BPF_JMP|BPF_JEQ|BPF_K,0,0,8,0);
	insns[n++] = MOV(6,0);
	insns[n++] = MOV(1,0);
	insns[n++] = I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,bad_pointer ? 16 : 8);
	insns[n++] = I(BPF_ALU64|BPF_MOV|BPF_K,id&15,3,(id>>4)&65535,id>>20);
	insns[n++] = CALL(id,4);
	insns[n++] = I(BPF_STX|BPF_MEM|BPF_DW,6,0,0,0);
	insns[n++] = MOVI(0,0);
	insns[n++] = EXIT;
	insns[n++] = MOVI(0,0);
	insns[n++] = EXIT;
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = n;
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = log_size;
	attr.log_level = 2;
	return bpf_cmd(BPF_PROG_LOAD, &attr);
}

int main(void)
{
	static const uint8_t native[] = {0x48,0x0f,0xc7,0xf8,0x0f,0x92,0x07};
	struct bpf_prog_info info = {};
	struct result result = {};
	union bpf_attr attr = {};
	struct btf *btf;
	uint32_t info_len = sizeof(info), key = 0, jit_len;
	uint8_t *jit;
	char log[1 << 20] = {};
	int id, map, prog, bad, hits = 0, successes = 0;

	btf = btf__load_vmlinux_btf();
	if (libbpf_get_error(btf)) return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_rdseed64", BTF_KIND_FUNC);
	printf("RDSEED64_BTF_ID=%d\n", id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_rdseed", sizeof(key),
			     sizeof(result), 1, NULL);
	if (map < 0) return 1;
	prog = load_probe(id, map, 0, log, sizeof(log));
	printf("RDSEED64_PROG_LOAD=%d errno=%d\nVERIFIER_RDSEED64_BEGIN\n%s\nVERIFIER_RDSEED64_END\n",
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
	for (uint32_t i = 0; i + sizeof(native) <= info.jited_prog_len; i++)
		if (!memcmp(jit + i, native, sizeof(native))) hits++;
	printf("RDSEED64_JIT_NATIVE_HITS=%d\n", hits);
	if (hits != 1) return 1;
	for (int cpu = 0; cpu < 4; cpu++) {
		cpu_set_t set;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set)) return 1;
		for (int round = 0; round < 16; round++) {
			attr = (union bpf_attr){};
			attr.test.prog_fd = prog;
			if (bpf_cmd(BPF_PROG_TEST_RUN, &attr) ||
			    bpf_map_lookup_elem(map, &key, &result) ||
			    result.success > 1)
				return 1;
			successes += result.success;
		}
		printf("RDSEED64_CPU_PASS=%d rounds=16\n", cpu);
	}
	printf("RDSEED64_SUCCESSES=%d/64\n", successes);
	memset(log, 0, sizeof(log));
	bad = load_probe(id, map, 1, log, sizeof(log));
	printf("RDSEED64_BAD_POINTER_LOAD=%d errno=%d\nVERIFIER_RDSEED64_BAD_BEGIN\n%s\nVERIFIER_RDSEED64_BAD_END\n",
	       bad, errno, log);
	if (bad >= 0) return 1;
	free(jit);
	close(prog);
	close(map);
	btf__free(btf);
	return 0;
}
