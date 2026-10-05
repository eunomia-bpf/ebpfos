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
#include <linux/filter.h>
typedef uint8_t u8;
#define SHA256_DIGEST_SIZE 32
#include "pointer_tag.generated.h"

#define I(C,D,S,O,V) ((struct bpf_insn){.code=C,.dst_reg=D,.src_reg=S,.off=O,.imm=V})
#define MOV(D,S) I(BPF_ALU64|BPF_MOV|BPF_X,D,S,0,0)
#define IMM(D,V) I(BPF_ALU64|BPF_MOV|BPF_K,D,0,0,V)
#define ADD(D,V) I(BPF_ALU64|BPF_ADD|BPF_K,D,0,0,V)
#define CALL(V,S) I(BPF_JMP|BPF_CALL,0,S,0,V)
#define LD(D,S,O) I(BPF_LDX|BPF_MEM|BPF_DW,D,S,O,0)
#define ST(D,S,O) I(BPF_STX|BPF_MEM|BPF_DW,D,S,O,0)
#define EXIT I(BPF_JMP|BPF_EXIT,0,0,0,0)

struct value { uint64_t flags, masked, payload, observed; };

static int cmd(enum bpf_cmd operation, union bpf_attr *attribute)
{
	return syscall(__NR_bpf, operation, attribute, sizeof(*attribute));
}

static int load(int id, int map, int mask, int bad, int task, int pid_offset,
		char *log, size_t log_size)
{
	struct bpf_insn p[32];
	union bpf_attr a = {};
	uint64_t payload = (uint64_t)id << 8 | mask;
	int n = 0, branch;

	if (task) {
		p[n++] = CALL(BPF_FUNC_get_current_task_btf, 0);
		p[n++] = MOV(7, 0);
	}
	p[n++] = I(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
	p[n++] = MOV(2,10);
	p[n++] = ADD(2,-4);
	p[n++] = I(BPF_LD|BPF_IMM|BPF_DW,1,BPF_PSEUDO_MAP_FD,0,map);
	p[n++] = I(0,0,0,0,0);
	p[n++] = CALL(BPF_FUNC_map_lookup_elem,0);
	branch = n;
	p[n++] = I(BPF_JMP|BPF_JEQ|BPF_K,0,0,0,0);
	p[n++] = MOV(6,0);
	p[n++] = task ? MOV(1,7) : MOV(1,6);
	if (!task) p[n++] = ADD(1,16);
	if (bad == 1) p[n++] = IMM(1,0x1234); /* no pointer provenance */
	p[n++] = bad == 3 ? MOV(2,6) : LD(2,6,0);
	p[n++] = MOV(3,6);
	p[n++] = ADD(3,bad == 2 ? 32 : 8); /* checked flag output */
	p[n++] = I(BPF_ALU64|BPF_MOV|BPF_K,payload&15,3,
		   (payload>>4)&65535,payload>>20);
	p[n++] = CALL(id,4);
	p[n++] = task ? I(BPF_LDX|BPF_MEM|BPF_W,4,0,pid_offset,0) : LD(4,0,0);
	p[n++] = ST(6,4,24); /* dereference the returned typed pointer */
	p[n++] = IMM(0,0);
	p[n++] = EXIT;
	p[branch].off = n - branch - 1;
	p[n++] = IMM(0,0);
	p[n++] = EXIT;
	a.prog_type = BPF_PROG_TYPE_SYSCALL;
	a.prog_flags = BPF_F_SLEEPABLE;
	a.insns = (uintptr_t)p;
	a.insn_cnt = n;
	a.license = (uintptr_t)"GPL";
	a.log_buf = (uintptr_t)log;
	a.log_size = log_size;
	a.log_level = 2;
	return cmd(BPF_PROG_LOAD, &a);
}

static int native_hits(int program, const uint8_t *native, size_t length)
{
	struct bpf_prog_info info = {};
	uint32_t size = sizeof(info), bytes;
	uint8_t *code;
	int hits = 0;

	if (bpf_obj_get_info_by_fd(program, &info, &size) || !info.jited_prog_len)
		return -1;
	bytes = info.jited_prog_len;
	code = calloc(bytes,1);
	if (!code) return -1;
	memset(&info,0,sizeof(info));
	info.jited_prog_len = bytes;
	info.jited_prog_insns = (uintptr_t)code;
	if (bpf_obj_get_info_by_fd(program,&info,&size)) { free(code); return -1; }
	for (uint32_t i = 0; i + length <= bytes; i++)
		if (!memcmp(code+i,native,length)) hits++;
	free(code);
	return hits;
}

int main(int argc, char **argv)
{
	if (argc > 2) return 2;
	struct btf *btf = btf__load_vmlinux_btf();
	const struct btf_type *type;
	const struct btf_member *member;
	char *log = calloc(1,1<<20);
	uint32_t key = 0;
	int id, map, task_id, pid_offset = -1;

	if (libbpf_get_error(btf) || !log) return 1;
	id = argc == 2 ? strtol(argv[1], NULL, 10) :
		btf__find_by_name_kind(btf,"bpf_ebpfos_kop_ptr_tag_parts",BTF_KIND_FUNC);
	task_id = btf__find_by_name_kind(btf,"task_struct",BTF_KIND_STRUCT);
	if (id <= 0 || task_id <= 0) return 1;
	type = btf__type_by_id(btf,task_id);
	member = btf_members(type);
	for (int i = 0; i < btf_vlen(type); i++)
		if (!strcmp(btf__name_by_offset(btf,member[i].name_off),"pid"))
			pid_offset = btf_member_bit_offset(type,i)/8;
	if (pid_offset < 0 || pid_offset > 32767) return 1;
	map = bpf_map_create(BPF_MAP_TYPE_ARRAY,"ptr_tags",sizeof(key),
			     sizeof(struct value),1,NULL);
	if (map < 0) return 1;
	printf("PTR_TAG_BTF_ID=%d PID_OFFSET=%d\n",id,pid_offset);
	for (unsigned index = 0; index < sizeof(ebpfos_ptr_tag_specs)/sizeof(ebpfos_ptr_tag_specs[0]); index++) {
		int mask = ebpfos_ptr_tag_specs[index].mask;
		for (int task = 0; task < 2; task++) {
			int program = load(id,map,mask,0,task,pid_offset,log,1<<20);
			printf("PTR_TAG_LOAD mask=%d task=%d fd=%d errno=%d\n%s\n",mask,task,program,errno,log);
			if (program < 0) return 1;
			int hits = native_hits(program,ebpfos_ptr_tag_specs[index].native,ebpfos_ptr_tag_specs[index].native_len);
			printf("PTR_TAG_JIT_NATIVE_HITS mask=%d task=%d hits=%d\n",mask,task,hits);
			if (hits != 1) return 1;
			for (int cpu = 0; cpu < 4; cpu++) {
				cpu_set_t set;
				CPU_ZERO(&set); CPU_SET(cpu,&set);
				if (sched_setaffinity(0,sizeof(set),&set)) {
					perror("PTR_TAG_AFFINITY"); return 1;
				}
				for (int round = 0; round < 16; round++) {
					struct value value = { .flags = UINT64_MAX - round,
						.payload = 0xfeed0123456789abULL };
					uint64_t expected = task ? (uint64_t)getpid() : value.payload;
					union bpf_attr a = {};
					if (bpf_map_update_elem(map,&key,&value,BPF_ANY)) {
						perror("PTR_TAG_MAP_UPDATE"); return 1;
					}
					a.test.prog_fd = program;
					int rc = cmd(BPF_PROG_TEST_RUN,&a), error = errno;
					int lookup = bpf_map_lookup_elem(map,&key,&value);
					if (rc || a.test.retval || lookup ||
					    value.masked != (value.flags & mask) || value.observed != expected) {
						printf("PTR_TAG_RUN_FAIL mask=%d task=%d cpu=%d round=%d rc=%d errno=%d retval=%u lookup=%d flags=%llx masked=%llx observed=%llx expected=%llx\n",
						       mask,task,cpu,round,rc,error,a.test.retval,lookup,
						       (unsigned long long)value.flags,(unsigned long long)value.masked,
						       (unsigned long long)value.observed,(unsigned long long)expected);
						return 1;
					}
				}
				printf("PTR_TAG_CPU_PASS mask=%d task=%d cpu=%d rounds=16\n",mask,task,cpu);
			}
			close(program);
		}
	}
	for (int bad = 1; bad <= 4; bad++) {
		int program = load(id,map,bad == 4 ? 5 : 3,bad,0,pid_offset,log,1<<20);
		printf("PTR_TAG_NEGATIVE kind=%d fd=%d errno=%d\n%s\n",bad,program,errno,log);
		if (program >= 0) { close(program); return 1; }
	}
	puts("PTR_TAG_PROBE_PASS");
	close(map); btf__free(btf); free(log);
	return 0;
}
