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

#define INSN(C,D,S,O,I) ((struct bpf_insn){ .code=C, .dst_reg=D, .src_reg=S, .off=O, .imm=I })
#define MOV(D,S) INSN(BPF_ALU64|BPF_MOV|BPF_X,D,S,0,0)
#define MOVI(D,I) INSN(BPF_ALU64|BPF_MOV|BPF_K,D,0,0,I)
#define ADDI(D,I) INSN(BPF_ALU64|BPF_ADD|BPF_K,D,0,0,I)
#define CALL(I,S) INSN(BPF_JMP|BPF_CALL,0,S,0,I)
#define EXIT INSN(BPF_JMP|BPF_EXIT,0,0,0,0)

static int bpf_cmd(enum bpf_cmd cmd, union bpf_attr *attr)
{
	return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

static uint64_t ordered_tsc(void)
{
	uint32_t low, high;
	__asm__ __volatile__("lfence; rdtsc" : "=a"(low), "=d"(high) :: "memory");
	return ((uint64_t)high << 32) | low;
}

static uint64_t ordered_rdtscp(uint32_t *aux)
{
	uint32_t low, high;
	__asm__ __volatile__("lfence; rdtscp; lfence"
			     : "=a"(low), "=d"(high), "=c"(*aux) :: "memory");
	return ((uint64_t)high << 32) | low;
}

struct rdtscp_result {
	uint64_t tsc;
	uint32_t aux;
	uint32_t padding;
};

static int run_rdtscp(struct btf *btf)
{
	static const uint8_t native[] = {
		0x0f, 0x01, 0xf9, 0x89, 0x0f, 0x48, 0xc1, 0xe2,
		0x20, 0x48, 0x09, 0xd0
	};
	struct bpf_insn insns[20];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	struct rdtscp_result result;
	uint32_t info_len = sizeof(info), jit_len, key = 0;
	uint8_t *jit;
	char log[1 << 20] = {};
	int id, map, prog, n = 0, hits = 0;

	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_rdtscp", BTF_KIND_FUNC);
	printf("RDTSCP_BTF_ID=%d\n", id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_rdtscp", sizeof(key),
			     sizeof(result), 1, NULL);
	if (map < 0) { perror("rdtscp map create"); return 1; }
	insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = ADDI(2,-4);
	insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = INSN(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,8,0);
	insns[n++] = MOV(6,0);
	insns[n++] = MOV(1,0);
	insns[n++] = ADDI(1,8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,id&15,3,(id>>4)&65535,id>>20);
	insns[n++] = CALL(id,4);
	insns[n++] = INSN(BPF_STX|BPF_MEM|BPF_DW,6,0,0,0);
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
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("RDTSCP_PROG_LOAD=%d errno=%d\nVERIFIER_RDTSCP_BEGIN\n%s\nVERIFIER_RDTSCP_END\n",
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
	printf("RDTSCP_JIT_NATIVE_HITS=%d\n", hits);
	if (hits != 1) return 1;
	for (int cpu = 0; cpu < 4; cpu++) {
		cpu_set_t set;
		uint32_t aux_before, aux_after;
		uint64_t before, after;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set)) return 1;
		for (int round = 0; round < 16; round++) {
			attr = (union bpf_attr){};
			attr.test.prog_fd = prog;
			before = ordered_rdtscp(&aux_before);
			if (bpf_cmd(BPF_PROG_TEST_RUN, &attr)) return 1;
			after = ordered_rdtscp(&aux_after);
			if (bpf_map_lookup_elem(map, &key, &result)) return 1;
			if (result.tsc < before || result.tsc > after ||
			    result.aux != aux_before || result.aux != aux_after) {
				printf("RDTSCP_MISMATCH cpu=%d round=%d before=%llu value=%llu after=%llu aux=%u/%u/%u\n",
				       cpu, round, (unsigned long long)before,
				       (unsigned long long)result.tsc,
				       (unsigned long long)after, aux_before,
				       result.aux, aux_after);
				return 1;
			}
		}
		printf("RDTSCP_CPU_PASS=%d rounds=16\n", cpu);
	}
	return 0;
}

int main(void)
{
	static const uint8_t native[] = {
		0x0f, 0x31, 0x48, 0xc1, 0xe2, 0x20, 0x48, 0x09, 0xd0
	};
	struct bpf_insn insns[20];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	struct btf *btf;
	uint32_t info_len = sizeof(info), jit_len, key = 0;
	uint8_t *jit;
	uint64_t value;
	char log[1 << 20] = {};
	int id, map, prog, n = 0, hits = 0;

	btf = btf__load_vmlinux_btf();
	if (!btf) return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_rdtsc", BTF_KIND_FUNC);
	printf("RDTSC_BTF_ID=%d\n", id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_tsc", sizeof(key),
			     sizeof(value), 1, NULL);
	if (map < 0) { perror("map create"); return 1; }
	insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = ADDI(2,-4);
	insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = INSN(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,6,0);
	insns[n++] = MOV(6,0);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,id&15,3,(id>>4)&65535,id>>20);
	insns[n++] = CALL(id,4);
	insns[n++] = INSN(BPF_STX|BPF_MEM|BPF_DW,6,0,0,0);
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
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("RDTSC_PROG_LOAD=%d errno=%d\nVERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n",
	       prog, errno, log);
	if (prog < 0) return 1;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) {
		printf("RDTSC_GET_INFO_ERR=%d\n", errno);
		return 1;
	}
	printf("RDTSC_JIT_LEN=%u\n", info.jited_prog_len);
	if (!info.jited_prog_len) return 1;
	jit_len = info.jited_prog_len;
	jit = calloc(jit_len, 1);
	if (!jit) return 1;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = jit_len;
	info.jited_prog_insns = (uintptr_t)jit;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) {
		printf("RDTSC_GET_JIT_ERR=%d\n", errno);
		return 1;
	}
	for (uint32_t i = 0; i + sizeof(native) <= info.jited_prog_len; i++)
		if (!memcmp(jit + i, native, sizeof(native))) hits++;
	printf("RDTSC_JIT_NATIVE_HITS=%d\n", hits);
	if (hits != 1 || sysconf(_SC_NPROCESSORS_ONLN) != 4) return 1;
	for (int cpu = 0; cpu < 4; cpu++) {
		cpu_set_t set;
		uint64_t before, after;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set)) return 1;
		for (int round = 0; round < 16; round++) {
			attr = (union bpf_attr){};
			attr.test.prog_fd = prog;
			before = ordered_tsc();
			if (bpf_cmd(BPF_PROG_TEST_RUN, &attr)) return 1;
			after = ordered_tsc();
			if (bpf_map_lookup_elem(map, &key, &value)) return 1;
			if (value < before || value > after) {
				printf("RDTSC_MISMATCH cpu=%d round=%d before=%llu value=%llu after=%llu\n",
				       cpu, round, (unsigned long long)before,
				       (unsigned long long)value,
				       (unsigned long long)after);
				return 1;
			}
		}
		printf("RDTSC_CPU_PASS=%d rounds=16\n", cpu);
	}
	return run_rdtscp(btf);
}
