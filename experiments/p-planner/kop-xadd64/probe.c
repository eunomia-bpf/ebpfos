// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define INSN(C, D, S, O, I) ((struct bpf_insn){ .code=C, .dst_reg=D, .src_reg=S, .off=O, .imm=I })
#define MOV(D, S) INSN(BPF_ALU64|BPF_MOV|BPF_X,D,S,0,0)
#define MOVI(D, I) INSN(BPF_ALU64|BPF_MOV|BPF_K,D,0,0,I)
#define ADDI(D, I) INSN(BPF_ALU64|BPF_ADD|BPF_K,D,0,0,I)
#define CALL(I, S) INSN(BPF_JMP|BPF_CALL,0,S,0,I)
#define EXIT INSN(BPF_JMP|BPF_EXIT,0,0,0,0)
#define KOP_SIDECAR 3
#define KOP_CALL 4
#define ROUNDS 1000

struct worker {
	int prog;
	int cpu;
	int error;
	uint64_t sum;
};
static uint64_t native_counter;

static int bpf_cmd(enum bpf_cmd cmd, union bpf_attr *attr)
{
	return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

static void *run_worker(void *arg)
{
	struct worker *w = arg;
	cpu_set_t set;
	union bpf_attr attr = {};
	int i;

	CPU_ZERO(&set);
	CPU_SET(w->cpu, &set);
	if (pthread_setaffinity_np(pthread_self(), sizeof(set), &set)) {
		w->error = 1;
		return NULL;
	}
	for (i = 0; i < ROUNDS; i++) {
		attr.test.prog_fd = w->prog;
		if (bpf_cmd(BPF_PROG_TEST_RUN, &attr)) {
			w->error = errno;
			return NULL;
		}
		w->sum += attr.test.retval;
		__atomic_fetch_add(&native_counter, 1, __ATOMIC_SEQ_CST);
	}
	return NULL;
}

int main(void)
{
	struct btf *btf;
	struct bpf_insn insns[16];
	struct worker workers[4] = {};
	pthread_t threads[4];
	union bpf_attr attr = {};
	char log[1 << 20] = {};
	uint64_t value, sum = 0;
	uint32_t key = 0;
	int btf_id, map, prog, i, n = 0;
	static const uint8_t emitted[] = {
		0x48, 0x89, 0xf0, 0xf0, 0x48, 0x0f, 0xc1, 0x07
	};
	struct bpf_prog_info info = {};
	uint32_t info_len = sizeof(info), jited_len;
	uint8_t *jited = NULL;
	int found = 0;

	btf = btf__load_vmlinux_btf();
	if (!btf) { perror("vmlinux BTF"); return 1; }
	btf_id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_xadd64", BTF_KIND_FUNC);
	printf("BTF_ID %d\n", btf_id);
	if (btf_id <= 0) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY, "kop_counter", sizeof(key),
			     sizeof(value), 1, NULL);
	if (map < 0) { perror("map create"); return 1; }
	value = 0;
	if (bpf_map_update_elem(map, &key, &value, BPF_ANY)) return 1;

	insns[n++] = INSN(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	insns[n++] = MOV(2,10);
	insns[n++] = ADDI(2,-4);
	insns[n++] = INSN(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);
	insns[n++] = INSN(0,0,0,0,0);
	insns[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	insns[n++] = INSN(BPF_JMP|BPF_JEQ|BPF_K,0,0,5,0);
	insns[n++] = MOV(1,0);
	insns[n++] = MOVI(2,1);
	insns[n++] = INSN(BPF_ALU64|BPF_MOV|BPF_K,btf_id&15,KOP_SIDECAR,
			       (btf_id>>4)&65535,btf_id>>20);
	insns[n++] = CALL(btf_id,KOP_CALL);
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
	printf("PROG_LOAD fd=%d errno=%d\nVERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n",
	       prog, errno, log);
	if (prog < 0) return 1;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) {
		perror("BPF_OBJ_GET_INFO_BY_FD length");
		return 1;
	}
	printf("JIT_LEN %u\n", info.jited_prog_len);
	if (!info.jited_prog_len) return 1;
	jited_len = info.jited_prog_len;
	jited = calloc(jited_len, 1);
	if (!jited) return 1;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = jited_len;
	info.jited_prog_insns = (uintptr_t)jited;
	if (bpf_obj_get_info_by_fd(prog, &info, &info_len)) {
		perror("BPF_OBJ_GET_INFO_BY_FD bytes");
		return 1;
	}
	for (i = 0; i + (int)sizeof(emitted) <= (int)info.jited_prog_len; i++)
		if (!memcmp(jited + i, emitted, sizeof(emitted))) found++;
	printf("JIT_XADD64_BYTES %d\n", found);
	if (found != 1) return 1;
	if (sysconf(_SC_NPROCESSORS_ONLN) != 4) return 1;
	for (i = 0; i < 4; i++) {
		workers[i].prog = prog;
		workers[i].cpu = i;
		if (pthread_create(&threads[i], NULL, run_worker, &workers[i])) return 1;
	}
	for (i = 0; i < 4; i++) {
		pthread_join(threads[i], NULL);
		if (workers[i].error) {
			printf("WORKER_ERROR cpu=%d errno=%d\n", i, workers[i].error);
			return 1;
		}
		sum += workers[i].sum;
	}
	if (bpf_map_lookup_elem(map, &key, &value)) return 1;
	printf("RESULT kop=%llu native=%llu old_sum=%llu expected_sum=%llu\n",
	       (unsigned long long)value,
	       (unsigned long long)native_counter,
	       (unsigned long long)sum,
	       (unsigned long long)(3999ULL * 4000 / 2));
	return !(value == native_counter && value == 4000 &&
		  sum == 3999ULL * 4000 / 2);
}
