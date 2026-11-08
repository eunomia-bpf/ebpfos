// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <sched.h>
#include <stdbool.h>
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

static uint64_t read_flags(void)
{
	uint64_t flags;

	__asm__ __volatile__("pushfq; popq %0" : "=r"(flags) :: "memory");
	return flags;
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

struct cpuid_result {
	uint64_t eax_ebx;
	uint64_t ecx_edx;
};

static int run_pointer_effect(struct btf *btf, const char *opcode,
			      const char *function, const uint8_t *native,
			      size_t native_len)
{
	struct bpf_insn insns[16];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	uint32_t info_len = sizeof(info), key = 0, jit_len;
	uint64_t value = 0x5a8f43c219e76bd0ULL, observed;
	uint8_t *jit;
	char log[1 << 20] = {};
	int id, map, prog, n = 0, hits = 0;

	id = btf__find_by_name_kind(btf, function, BTF_KIND_FUNC);
	printf("%s_BTF_ID=%d\n", opcode, id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_cache", sizeof(key),
			     sizeof(value), 1, NULL);
	if (map < 0 || bpf_map_update_elem(map, &key, &value, 0)) return 1;
	insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = ADDI(2,-4);
	insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = INSN(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,4,0);
	insns[n++] = MOV(1,0);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,id&15,3,(id>>4)&65535,id>>20);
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
	printf("%s_PROG_LOAD=%d errno=%d\nVERIFIER_%s_BEGIN\n%s\nVERIFIER_%s_END\n",
	       opcode, prog, errno, opcode, log, opcode);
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
	for (uint32_t i = 0; i + native_len <= info.jited_prog_len; i++)
		if (!memcmp(jit + i, native, native_len)) hits++;
	printf("%s_JIT_NATIVE_HITS=%d\n", opcode, hits);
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
			    attr.test.retval != 0 ||
			    bpf_map_lookup_elem(map, &key, &observed) ||
			    observed != value) return 1;
		}
		printf("%s_CPU_PASS=%d rounds=16\n", opcode, cpu);
	}
	free(jit);
	close(prog);
	close(map);
	return 0;
}

static int run_invlpg_addr(struct btf *btf)
{
	static const uint8_t native[] = {0x0f, 0x01, 0x3f, 0x31, 0xc0};
	static const uint64_t addresses[] = {
		0, 0x4000000000000000ULL, 0xffff800000000000ULL
	};
	struct bpf_insn insns[16];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	uint32_t info_len = sizeof(info), key = 0, jit_len;
	uint8_t *jit;
	char log[1 << 20] = {};
	int id, map, prog, n = 0, hits = 0;

	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_invlpg", BTF_KIND_FUNC);
	printf("INVLPG_ADDR_BTF_ID=%d\n", id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_invlpg_addr",
			     sizeof(key), sizeof(uint64_t), 1, NULL);
	if (map < 0) return 1;
	insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = ADDI(2,-4);
	insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = INSN(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,5,0);
	insns[n++] = INSN(BPF_LDX|BPF_MEM|BPF_DW,1,0,0,0);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,id&15,3,(id>>4)&65535,id>>20);
	insns[n++] = CALL(id,4);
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
	printf("INVLPG_ADDR_PROG_LOAD=%d errno=%d\nVERIFIER_INVLPG_ADDR_BEGIN\n%s\nVERIFIER_INVLPG_ADDR_END\n",
	       prog, prog < 0 ? errno : 0, log);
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
	printf("INVLPG_ADDR_JIT_NATIVE_HITS=%d\n", hits);
	if (hits != 1) return 1;
	for (int cpu = 0; cpu < 4; cpu++) {
		cpu_set_t set;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set)) return 1;
		for (unsigned int j = 0; j < sizeof(addresses)/sizeof(addresses[0]); j++) {
			if (bpf_map_update_elem(map, &key, &addresses[j], 0)) return 1;
			for (int round = 0; round < 16; round++) {
				attr = (union bpf_attr){};
				attr.test.prog_fd = prog;
				if (bpf_cmd(BPF_PROG_TEST_RUN, &attr) || attr.test.retval)
					return 1;
			}
		}
		printf("INVLPG_ADDR_CPU_PASS=%d addresses=3 rounds=16\n", cpu);
	}
	free(jit);
	close(prog);
	close(map);
	return 0;
}

static int run_cpuid(struct btf *btf)
{
	static const uint8_t native[] = {
		0x53, 0x89, 0xf8, 0x89, 0xf1, 0x49, 0x89, 0xd0,
		0x0f, 0xa2, 0x48, 0xc1, 0xe3, 0x20, 0x48, 0x09,
		0xd8, 0x48, 0xc1, 0xe2, 0x20, 0x48, 0x09, 0xd1,
		0x49, 0x89, 0x08, 0x5b
	};
	const uint32_t leaves[][2] = {{0, 0}, {1, 0}, {7, 0}, {7, 1}};
	struct bpf_prog_info info = {};
	uint32_t info_len, key = 0;
	int id, map;

	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_cpuid", BTF_KIND_FUNC);
	printf("CPUID_BTF_ID=%d\n", id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_cpuid", sizeof(key),
			     sizeof(struct cpuid_result), 1, NULL);
	if (map < 0) return 1;
	for (int cpu = 0; cpu < 4; cpu++) {
		cpu_set_t set;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set)) return 1;
		for (unsigned int j = 0; j < sizeof(leaves) / sizeof(leaves[0]); j++) {
			struct bpf_insn insns[20];
			union bpf_attr attr = {};
			struct cpuid_result actual;
			uint32_t eax = leaves[j][0], ebx, ecx = leaves[j][1], edx;
			uint8_t *jit;
			char log[1 << 20] = {};
			int n = 0, prog, hits = 0;

			insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
			insns[n++] = MOV(2,10);
			insns[n++] = ADDI(2,-4);
			insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
			insns[n++] = INSN(0,0,0,0,0);
			insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
			insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,10,0);
			insns[n++] = MOV(6,0);
			insns[n++] = MOVI(1,leaves[j][0]);
			insns[n++] = MOVI(2,leaves[j][1]);
			insns[n++] = MOV(3,6);
			insns[n++] = ADDI(3,8);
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
			printf("CPUID_PROG_LOAD cpu=%d leaf=%u subleaf=%u fd=%d errno=%d\nVERIFIER_CPUID_BEGIN\n%s\nVERIFIER_CPUID_END\n",
			       cpu, leaves[j][0], leaves[j][1], prog, errno, log);
			if (prog < 0) return 1;
			memset(&info, 0, sizeof(info));
			info_len = sizeof(info);
			if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) {
				printf("CPUID_GET_INFO_ERR=%d\n", errno);
				return 1;
			}
			printf("CPUID_JIT_LEN=%u\n", info.jited_prog_len);
			if (!info.jited_prog_len) return 1;
			jit = calloc(info.jited_prog_len, 1);
			if (!jit) return 1;
			{
				uint32_t jit_len = info.jited_prog_len;
				memset(&info, 0, sizeof(info));
				info.jited_prog_len = jit_len;
			}
			info.jited_prog_insns = (uintptr_t)jit;
			if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) {
				printf("CPUID_GET_JIT_ERR=%d\n", errno);
				return 1;
			}
			for (uint32_t i = 0; i + sizeof(native) <= info.jited_prog_len; i++)
				if (!memcmp(jit + i, native, sizeof(native))) hits++;
			printf("CPUID_JIT_NATIVE_HITS=%d\n", hits);
			if (hits != 1) return 1;
			attr = (union bpf_attr){};
			attr.test.prog_fd = prog;
			if (bpf_cmd(BPF_PROG_TEST_RUN, &attr) ||
			    bpf_map_lookup_elem(map, &key, &actual)) return 1;
			__asm__ __volatile__("cpuid" : "+a"(eax), "=b"(ebx),
					     "+c"(ecx), "=d"(edx));
			if (actual.eax_ebx != ((uint64_t)ebx << 32 | eax) ||
			    actual.ecx_edx != ((uint64_t)edx << 32 | ecx)) {
				printf("CPUID_MISMATCH cpu=%d leaf=%u subleaf=%u\n",
				       cpu, leaves[j][0], leaves[j][1]);
				return 1;
			}
			free(jit);
			close(prog);
		}
		printf("CPUID_CPU_PASS=%d leaves=4\n", cpu);
	}
	return 0;
}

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

static int run_pushf64(struct btf *btf)
{
	static const uint8_t native[] = {0x9c, 0x58};
	struct bpf_insn insns[16];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	uint32_t info_len = sizeof(info), key = 0, jit_len;
	uint64_t observed;
	uint8_t *jit;
	char log[1 << 20] = {};
	int id, map, prog, n = 0, hits = 0;

	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_pushf64", BTF_KIND_FUNC);
	printf("PUSHF64_BTF_ID=%d\n", id);
	if (id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_flags", sizeof(key),
			     sizeof(observed), 1, NULL);
	if (map < 0) return 1;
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
	printf("PUSHF64_PROG_LOAD=%d errno=%d\nVERIFIER_PUSHF64_BEGIN\n%s\nVERIFIER_PUSHF64_END\n",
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
	printf("PUSHF64_JIT_NATIVE_HITS=%d\n", hits);
	if (hits != 1) return 1;
	for (int cpu = 0; cpu < 4; cpu++) {
		cpu_set_t set;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set)) return 1;
		for (int round = 0; round < 16; round++) {
			uint64_t before = read_flags();

			attr = (union bpf_attr){};
			attr.test.prog_fd = prog;
			if (bpf_cmd(BPF_PROG_TEST_RUN, &attr) ||
			    bpf_map_lookup_elem(map, &key, &observed) ||
			    !(observed & 2) ||
			    ((observed ^ before) & 0x200)) return 1;
		}
		printf("PUSHF64_CPU_PASS=%d rounds=16\n", cpu);
	}
	free(jit);
	close(prog);
	close(map);
	return 0;
}

static int run_read_cr(struct btf *btf, int number, uint8_t modrm)
{
	const uint8_t native[] = {0x0f, 0x20, modrm};
	struct bpf_insn insns[20];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	uint32_t info_len = sizeof(info), key = 0, jit_len;
	uint64_t values[2];
	uint8_t *jit;
	char log[1 << 20] = {};
	char kop_name[64], service_name[64], label[16];
	int kop_id, service_id, map, prog, n = 0, hits = 0;

	snprintf(kop_name, sizeof(kop_name), "bpf_ebpfos_kop_read_cr%d", number);
	snprintf(service_name, sizeof(service_name), "bpf_ebpfos_x86_read_cr%d", number);
	snprintf(label, sizeof(label), "READ_CR%d", number);
	kop_id = btf__find_by_name_kind(btf, kop_name, BTF_KIND_FUNC);
	service_id = btf__find_by_name_kind(btf, service_name, BTF_KIND_FUNC);
	printf("%s_BTF_IDS=%d,%d\n", label, kop_id, service_id);
	if (kop_id <= 0 || service_id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_cr", sizeof(key),
			     sizeof(values), 1, NULL);
	if (map < 0) return 1;
	insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = ADDI(2,-4);
	insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = INSN(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,9,0);
	insns[n++] = MOV(6,0);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,kop_id&15,3,
			  (kop_id>>4)&65535,kop_id>>20);
	insns[n++] = CALL(kop_id,4);
	insns[n++] = MOV(7,0);
	insns[n++] = CALL(service_id,BPF_PSEUDO_KFUNC_CALL);
	insns[n++] = INSN(BPF_STX|BPF_MEM|BPF_DW,6,7,0,0);
	insns[n++] = INSN(BPF_STX|BPF_MEM|BPF_DW,6,0,8,0);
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
	printf("%s_PROG_LOAD=%d errno=%d\nVERIFIER_%s_BEGIN\n%s\nVERIFIER_%s_END\n",
	       label, prog, errno, label, log, label);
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
	printf("%s_JIT_NATIVE_HITS=%d\n", label, hits);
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
			    bpf_map_lookup_elem(map, &key, values) ||
			    values[0] != values[1]) {
				printf("%s_MISMATCH cpu=%d round=%d native=%llx service=%llx\n",
				       label, cpu, round, (unsigned long long)values[0],
				       (unsigned long long)values[1]);
				return 1;
			}
		}
		printf("%s_CPU_PASS=%d rounds=16\n", label, cpu);
	}
	free(jit);
	close(prog);
	close(map);
	return 0;
}

static int run_irq_pair(struct btf *btf, enum bpf_prog_type prog_type,
			const char *label, bool use_sti)
{
	static const uint8_t cli_native[] = {0x9c, 0x58, 0x48, 0x89, 0x07, 0xfa};
	static const uint8_t popf_native[] = {0x48, 0x8b, 0x07, 0x50, 0x9d};
	static const uint8_t sti_native[] = {0xfb, 0xb8, 0, 0, 0, 0};
	static const uint8_t packet[14] = {};
	const uint8_t *restore_native = use_sti ? sti_native : popf_native;
	size_t restore_len = use_sti ? sizeof(sti_native) : sizeof(popf_native);
	struct bpf_insn insns[24];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	uint32_t info_len = sizeof(info), jit_len;
	uint8_t *jit;
	char log[1 << 20] = {};
	int cli_id, restore_id, flags_id, prog, n = 0, cli_hits = 0, restore_hits = 0;

	cli_id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_cli_save", BTF_KIND_FUNC);
	restore_id = btf__find_by_name_kind(btf,
		use_sti ? "bpf_ebpfos_kop_sti_restore" :
			  "bpf_ebpfos_kop_popf64_restore", BTF_KIND_FUNC);
	flags_id = btf__find_by_name_kind(btf, "bpf_ebpfos_x86_pushf64", BTF_KIND_FUNC);
	printf("%s_BTF_IDS=%d,%d,%d\n", label, cli_id, restore_id, flags_id);
	if (cli_id <= 0 || restore_id <= 0 || flags_id <= 0) return 1;
	insns[n++] = CALL(flags_id, BPF_PSEUDO_KFUNC_CALL);
	insns[n++] = MOV(6,0);
	insns[n++] = MOV(1,10);
	insns[n++] = ADDI(1,-8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,cli_id&15,3,
			  (cli_id>>4)&65535,cli_id>>20);
	insns[n++] = CALL(cli_id,4);
	insns[n++] = MOV(1,10);
	insns[n++] = ADDI(1,-8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,restore_id&15,3,
			  (restore_id>>4)&65535,restore_id>>20);
	insns[n++] = CALL(restore_id,4);
	insns[n++] = CALL(flags_id, BPF_PSEUDO_KFUNC_CALL);
	insns[n++] = INSN(BPF_ALU64|BPF_AND|BPF_K,0,0,0,0x200);
	insns[n++] = INSN(BPF_ALU64|BPF_AND|BPF_K,6,0,0,0x200);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_X,0,6,2,0);
	insns[n++] = MOVI(0,1);
	insns[n++] = EXIT;
	insns[n++] = MOVI(0,0);
	insns[n++] = EXIT;
	attr.prog_type = prog_type;
	if (prog_type == BPF_PROG_TYPE_SYSCALL)
		attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = n;
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("%s_PROG_LOAD=%d errno=%d\nVERIFIER_%s_BEGIN\n%s\nVERIFIER_%s_END\n",
	       label, prog, prog < 0 ? errno : 0, label, log, label);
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
	for (uint32_t i = 0; i + sizeof(cli_native) <= info.jited_prog_len; i++)
		if (!memcmp(jit + i, cli_native, sizeof(cli_native))) cli_hits++;
	for (uint32_t i = 0; i + restore_len <= info.jited_prog_len; i++)
		if (!memcmp(jit + i, restore_native, restore_len)) restore_hits++;
	printf("%s_JIT_NATIVE_HITS=%d,%d\n", label, cli_hits, restore_hits);
	if (cli_hits != 1 || restore_hits != 1) return 1;
	free(jit);
	for (int cpu = 0; cpu < 4; cpu++) {
		cpu_set_t set;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set)) return 1;
		if (use_sti && !(read_flags() & 0x200)) return 1;
		for (int round = 0; round < 16; round++) {
			attr = (union bpf_attr){};
			attr.test.prog_fd = prog;
			if (prog_type == BPF_PROG_TYPE_SCHED_CLS) {
				attr.test.data_in = (uintptr_t)packet;
				attr.test.data_size_in = sizeof(packet);
			}
			if (bpf_cmd(BPF_PROG_TEST_RUN, &attr) || attr.test.retval) {
				printf("%s_MISMATCH cpu=%d round=%d retval=%u errno=%d\n",
				       label, cpu, round, attr.test.retval, errno);
				return 1;
			}
		}
		printf("%s_CPU_PASS=%d rounds=16\n", label, cpu);
	}
	close(prog);
	n = 0;
	insns[n++] = MOV(1,10);
	insns[n++] = ADDI(1,-8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,cli_id&15,3,
			  (cli_id>>4)&65535,cli_id>>20);
	insns[n++] = CALL(cli_id,4);
	insns[n++] = MOVI(0,0);
	insns[n++] = EXIT;
	memset(log, 0, sizeof(log));
	attr = (union bpf_attr){};
	attr.prog_type = prog_type;
	if (prog_type == BPF_PROG_TYPE_SYSCALL)
		attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = n;
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("%s_UNMATCHED_PROG_LOAD=%d errno=%d\nVERIFIER_%s_UNMATCHED_BEGIN\n%s\nVERIFIER_%s_UNMATCHED_END\n",
	       label, prog, errno, label, log, label);
	if (prog >= 0) close(prog);
	if (prog >= 0 || !strstr(log, "inside bpf_local_irq_save-ed region"))
		return 1;
	if (!use_sti)
		return 0;
	n = 0;
	insns[n++] = MOV(1,10);
	insns[n++] = ADDI(1,-8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,restore_id&15,3,
			  (restore_id>>4)&65535,restore_id>>20);
	insns[n++] = CALL(restore_id,4);
	insns[n++] = MOVI(0,0);
	insns[n++] = EXIT;
	memset(log, 0, sizeof(log));
	attr = (union bpf_attr){};
	attr.prog_type = prog_type;
	if (prog_type == BPF_PROG_TYPE_SYSCALL)
		attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = n;
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("%s_RESTORE_ONLY_PROG_LOAD=%d errno=%d\nVERIFIER_%s_RESTORE_ONLY_BEGIN\n%s\nVERIFIER_%s_RESTORE_ONLY_END\n",
	       label, prog, errno, label, log, label);
	if (prog >= 0) close(prog);
	return prog >= 0;
}

static int run_guarded_irq_pair(struct btf *btf, bool read_after_cli)
{
	static const uint8_t cli_native[] = {0x9c, 0x58, 0x48, 0x89, 0x07, 0xfa};
	static const uint8_t popf_native[] = {0x48, 0x8b, 0x07, 0x50, 0x9d};
	static const uint8_t sti_native[] = {0xfb, 0xb8, 0, 0, 0, 0};
	struct bpf_insn insns[32];
	struct bpf_prog_info info = {};
	union bpf_attr attr = {};
	uint32_t info_len = sizeof(info), jit_len;
	uint8_t *jit;
	char log[1 << 20] = {};
	int flags_id, cli_id, popf_id, sti_id, prog, n = 0;
	int cli_hits = 0, popf_hits = 0, sti_hits = 0;
	const char *label = read_after_cli ? "IRQ_GUARDED_FALSE" : "IRQ_GUARDED";

	flags_id = btf__find_by_name_kind(btf, "bpf_ebpfos_x86_pushf64", BTF_KIND_FUNC);
	cli_id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_cli_save", BTF_KIND_FUNC);
	popf_id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_popf64_restore", BTF_KIND_FUNC);
	sti_id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_sti_restore", BTF_KIND_FUNC);
	printf("%s_BTF_IDS=%d,%d,%d,%d\n", label, flags_id, cli_id,
	       popf_id, sti_id);
	if (flags_id <= 0 || cli_id <= 0 || popf_id <= 0 || sti_id <= 0)
		return 1;
	insns[n++] = CALL(flags_id, BPF_PSEUDO_KFUNC_CALL);
	insns[n++] = MOV(6, 0);
	insns[n++] = MOV(1, 10);
	insns[n++] = ADDI(1, -8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K, cli_id&15, 3,
			  (cli_id>>4)&65535, cli_id>>20);
	insns[n++] = CALL(cli_id, 4);
	/* A second RFLAGS read sees IF clear at runtime, but is unknown to BPF. */
	insns[n++] = read_after_cli ? CALL(flags_id, BPF_PSEUDO_KFUNC_CALL) : MOV(0, 6);
	insns[n++] = MOV(7, 0);
	/* The IF-clear branch consumes the verifier token with POPF64. */
	insns[n++] = INSN(BPF_JMP|BPF_JSET|BPF_K, 7, 0, 5, 0x200);
	insns[n++] = MOV(1, 10);
	insns[n++] = ADDI(1, -8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K, popf_id&15, 3,
			  (popf_id>>4)&65535, popf_id>>20);
	insns[n++] = CALL(popf_id, 4);
	insns[n++] = INSN(BPF_JMP|BPF_JA, 0, 0, 4, 0);
	/* The IF-set branch uses the bound STI opcode. */
	insns[n++] = MOV(1, 10);
	insns[n++] = ADDI(1, -8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K, sti_id&15, 3,
			  (sti_id>>4)&65535, sti_id>>20);
	insns[n++] = CALL(sti_id, 4);
	insns[n++] = CALL(flags_id, BPF_PSEUDO_KFUNC_CALL);
	insns[n++] = INSN(BPF_ALU64|BPF_AND|BPF_K, 0, 0, 0, 0x200);
	insns[n++] = INSN(BPF_ALU64|BPF_AND|BPF_K, 6, 0, 0, 0x200);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_X, 0, 6, 2, 0);
	insns[n++] = MOVI(0, 1);
	insns[n++] = EXIT;
	insns[n++] = INSN(BPF_ALU64|BPF_AND|BPF_K, 7, 0, 0, 0x200);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K, 7, 0, 2,
			  read_after_cli ? 0 : 0x200);
	insns[n++] = MOVI(0, 1);
	insns[n++] = EXIT;
	insns[n++] = MOVI(0, 0);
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
	printf("%s_PROG_LOAD=%d errno=%d\nVERIFIER_%s_BEGIN\n%s\nVERIFIER_%s_END\n",
	       label, prog, prog < 0 ? errno : 0, label, log, label);
	if (prog < 0)
		return 1;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len) || !info.jited_prog_len)
		return 1;
	jit_len = info.jited_prog_len;
	jit = calloc(jit_len, 1);
	if (!jit)
		return 1;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = jit_len;
	info.jited_prog_insns = (uintptr_t)jit;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len))
		return 1;
	for (uint32_t i = 0; i + sizeof(cli_native) <= info.jited_prog_len; i++)
		if (!memcmp(jit + i, cli_native, sizeof(cli_native))) cli_hits++;
	for (uint32_t i = 0; i + sizeof(popf_native) <= info.jited_prog_len; i++)
		if (!memcmp(jit + i, popf_native, sizeof(popf_native))) popf_hits++;
	for (uint32_t i = 0; i + sizeof(sti_native) <= info.jited_prog_len; i++)
		if (!memcmp(jit + i, sti_native, sizeof(sti_native))) sti_hits++;
	printf("%s_JIT_NATIVE_HITS=%d,%d,%d\n", label, cli_hits,
	       popf_hits, sti_hits);
	free(jit);
	if (cli_hits != 1 || popf_hits != 1 || sti_hits != 1)
		return 1;
	for (int cpu = 0; cpu < 4; cpu++) {
		cpu_set_t set;

		CPU_ZERO(&set);
		CPU_SET(cpu, &set);
		if (sched_setaffinity(0, sizeof(set), &set) || !(read_flags() & 0x200))
			return 1;
		for (int round = 0; round < 16; round++) {
			attr = (union bpf_attr){};
			attr.test.prog_fd = prog;
			if (bpf_cmd(BPF_PROG_TEST_RUN, &attr) || attr.test.retval) {
				printf("%s_MISMATCH cpu=%d round=%d retval=%u errno=%d\n",
				       label, cpu, round, attr.test.retval, errno);
				return 1;
			}
		}
		printf("%s_CPU_PASS=%d rounds=16\n", label, cpu);
	}
	close(prog);
	if (read_after_cli)
		return 0;
	/* An IF-clear exit without POPF must leave a live token and be rejected. */
	insns[11] = MOVI(0, 0);
	insns[12] = MOVI(0, 0);
	memset(log, 0, sizeof(log));
	attr = (union bpf_attr){};
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = n;
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("IRQ_GUARDED_UNMATCHED_PROG_LOAD=%d errno=%d\nVERIFIER_IRQ_GUARDED_UNMATCHED_BEGIN\n%s\nVERIFIER_IRQ_GUARDED_UNMATCHED_END\n",
	       prog, prog < 0 ? errno : 0, log);
	if (prog >= 0) {
		close(prog);
		return 1;
	}
	return strstr(log, "BPF_EXIT instruction in main prog cannot be used inside bpf_local_irq_save-ed region") ? 0 : 1;
}

static int run_irq_token_write_reject(struct btf *btf)
{
	struct bpf_insn insns[12];
	union bpf_attr attr = {};
	char log[1 << 20] = {};
	int cli_id, sti_id, prog, n = 0;

	cli_id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_cli_save", BTF_KIND_FUNC);
	sti_id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_sti_restore", BTF_KIND_FUNC);
	if (cli_id <= 0 || sti_id <= 0)
		return 1;
	insns[n++] = MOV(1, 10);
	insns[n++] = ADDI(1, -8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K, cli_id&15, 3,
			  (cli_id>>4)&65535, cli_id>>20);
	insns[n++] = CALL(cli_id, 4);
	insns[n++] = MOVI(2, 0x200);
	insns[n++] = INSN(BPF_STX|BPF_MEM|BPF_DW, 10, 2, -8, 0);
	insns[n++] = MOV(1, 10);
	insns[n++] = ADDI(1, -8);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K, sti_id&15, 3,
			  (sti_id>>4)&65535, sti_id>>20);
	insns[n++] = CALL(sti_id, 4);
	insns[n++] = MOVI(0, 0);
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
	printf("IRQ_TOKEN_WRITE_PROG_LOAD=%d errno=%d\nVERIFIER_IRQ_TOKEN_WRITE_BEGIN\n%s\nVERIFIER_IRQ_TOKEN_WRITE_END\n",
	       prog, prog < 0 ? errno : 0, log);
	if (prog >= 0) {
		close(prog);
		return 1;
	}
	return strstr(log, "expected an initialized irq flag as arg#0") ? 0 : 1;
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
	if (run_rdtscp(btf)) return 1;
	if (run_cpuid(btf)) return 1;
	if (run_pushf64(btf)) return 1;
	if (run_irq_pair(btf, BPF_PROG_TYPE_SCHED_CLS, "IRQ_PAIR", false)) return 1;
	if (run_irq_pair(btf, BPF_PROG_TYPE_SYSCALL, "IRQ_SYSCALL", false)) return 1;
	if (run_irq_pair(btf, BPF_PROG_TYPE_SCHED_CLS, "IRQ_STI_TC", true)) return 1;
	if (run_irq_pair(btf, BPF_PROG_TYPE_SYSCALL, "IRQ_STI_SYSCALL", true)) return 1;
	if (run_guarded_irq_pair(btf, false)) return 1;
	if (run_guarded_irq_pair(btf, true)) return 1;
	if (run_irq_token_write_reject(btf)) return 1;
	if (run_read_cr(btf, 0, 0xc0)) return 1;
	if (run_read_cr(btf, 2, 0xd0)) return 1;
	if (run_read_cr(btf, 3, 0xd8)) return 1;
	if (run_read_cr(btf, 4, 0xe0)) return 1;
	{
		static const uint8_t clflush[] = {0x0f, 0xae, 0x3f, 0x31, 0xc0};
		static const uint8_t clflushopt[] = {0x66, 0x0f, 0xae, 0x3f,
						  0x31, 0xc0};
		static const uint8_t clwb[] = {0x66, 0x0f, 0xae, 0x37,
					     0x31, 0xc0};
		static const uint8_t prefetcht0[] = {0x0f, 0x18, 0x0f,
						   0x31, 0xc0};
		static const uint8_t prefetchw[] = {0x0f, 0x0d, 0x0f,
						  0x31, 0xc0};

		if (run_pointer_effect(btf, "CLFLUSH", "bpf_ebpfos_kop_clflush",
				    clflush, sizeof(clflush))) return 1;
		if (run_pointer_effect(btf, "CLFLUSHOPT", "bpf_ebpfos_kop_clflushopt",
				    clflushopt, sizeof(clflushopt))) return 1;
		if (run_pointer_effect(btf, "CLWB", "bpf_ebpfos_kop_clwb",
				       clwb, sizeof(clwb))) return 1;
		if (run_invlpg_addr(btf)) return 1;
		if (run_pointer_effect(btf, "PREFETCHT0",
				       "bpf_ebpfos_kop_prefetcht0",
				       prefetcht0, sizeof(prefetcht0))) return 1;
		return run_pointer_effect(btf, "PREFETCHW",
					  "bpf_ebpfos_kop_prefetchw",
					  prefetchw, sizeof(prefetchw));
	}
}
