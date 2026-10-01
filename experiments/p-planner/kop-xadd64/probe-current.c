// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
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

static int task_pid_offset(const struct btf *btf)
{
	int id = btf__find_by_name_kind(btf, "task_struct", BTF_KIND_STRUCT);
	const struct btf_type *type;
	const struct btf_member *member;
	int i;

	if (id <= 0)
		return -1;
	type = btf__type_by_id(btf, id);
	member = btf_members(type);
	for (i = 0; i < btf_vlen(type); i++)
		if (!strcmp(btf__name_by_offset(btf, member[i].name_off), "pid"))
			return member[i].offset / 8;
	return -1;
}

int main(void)
{
	static const uint8_t native[] = { 0x65, 0x48, 0x8b, 0x04, 0x25 };
	struct btf *btf = btf__load_vmlinux_btf();
	struct bpf_insn insns[] = {
		INSN(BPF_ALU64|BPF_MOV|BPF_K,3,0,0,0),
		CALL(0, 4), /* BPF_PSEUDO_KOP_CALL in the target kernel UAPI. */
		INSN(BPF_LDX|BPF_MEM|BPF_W,6,0,0,0),
		CALL(BPF_FUNC_get_current_pid_tgid, 0),
		INSN(BPF_ALU|BPF_MOV|BPF_X,0,0,0,0),
		INSN(BPF_JMP|BPF_JEQ|BPF_X,0,6,2,0),
		INSN(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0), EXIT,
		INSN(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1), EXIT,
	};
	union bpf_attr attr = {};
	struct bpf_prog_info info = {};
	uint32_t info_len = sizeof(info), jit_len;
	char log[1 << 16] = {};
	uint8_t *jited;
	int id, offset, prog, hits = 0;
	unsigned i;

	if (!btf)
		return 1;
	id = btf__find_by_name_kind(btf, "bpf_ebpfos_kop_current_task", BTF_KIND_FUNC);
	offset = task_pid_offset(btf);
	printf("CURRENT_TASK_BTF_ID %d pid_offset=%d\n", id, offset);
	if (id <= 0 || offset < 0 || offset > 32767)
		return 1;
	insns[0].dst_reg = id & 15;
	insns[0].src_reg = 3;
	insns[0].off = (id >> 4) & 65535;
	insns[0].imm = id >> 20;
	insns[1].imm = id;
	insns[2].off = offset;
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insns = (uintptr_t)insns;
	attr.insn_cnt = sizeof(insns) / sizeof(insns[0]);
	attr.license = (uintptr_t)"GPL";
	attr.log_buf = (uintptr_t)log;
	attr.log_size = sizeof(log);
	attr.log_level = 2;
	prog = bpf_cmd(BPF_PROG_LOAD, &attr);
	printf("CURRENT_TASK load=%d\n", prog);
	if (prog < 0) { printf("VERIFIER_LOG\n%s\n", log); return 1; }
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
	for (i = 0; i + sizeof(native) <= jit_len; i++)
		if (!memcmp(jited + i, native, sizeof(native)))
			hits++;
	free(jited);
	attr = (union bpf_attr){};
	attr.test.prog_fd = prog;
	if (bpf_cmd(BPF_PROG_TEST_RUN, &attr))
		return 1;
	printf("CURRENT_TASK proof=accepted native_bytes=%d pid_matches=%u\n",
	       hits, attr.test.retval);
	close(prog);
	return hits != 1 || attr.test.retval != 1;
}
