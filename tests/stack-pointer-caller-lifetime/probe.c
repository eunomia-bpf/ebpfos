// SPDX-License-Identifier: MIT
/* A callee's stack pointer may reside in an ancestor's stack only while the
 * callee is alive. The ordinary verifier rule remains unchanged. */
#include <linux/bpf.h>

#define I(c, d, s, o, i) ((struct bpf_insn){ \
	.code = (c), .dst_reg = (d), .src_reg = (s), \
	.off = (o), .imm = (i) })

static char log_buf[1 << 16];
static int failures;

static int load(const char *name, int clear, int invariant, int expect,
		const char *rejection)
{
	struct bpf_insn code[] = {
		I(BPF_ALU64 | BPF_MOV | BPF_X, 1, 10, 0, 0),
		I(BPF_ALU64 | BPF_ADD | BPF_K, 1, 0, 0, -8),
		I(BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_CALL, 0, 2),
		I(BPF_ALU64 | BPF_MOV | BPF_K, 0, 0, 0, 0),
		I(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
		I(BPF_ALU64 | BPF_MOV | BPF_X, 2, 10, 0, 0),
		I(BPF_ALU64 | BPF_ADD | BPF_K, 2, 0, 0, -8),
		I(BPF_STX | BPF_DW | BPF_MEM, 1, 2, 0, 0),
		I(BPF_ST | BPF_DW | BPF_MEM, 1, 0, 0, 0),
		I(BPF_ALU64 | BPF_MOV | BPF_K, 0, 0, 0, 0),
		I(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
	};
	union bpf_attr attr = {};
	int fd, ok;

	if (!clear) {
		code[8] = code[9];
		code[9] = code[10];
	}
	memset(log_buf, 0, sizeof(log_buf));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE |
		(invariant ? BPF_F_EBPFOS_INVARIANTS : 0);
	attr.insn_cnt = clear ? 11 : 10;
	attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buf;
	attr.log_size = sizeof(log_buf);
	attr.log_level = 1;
	fd = syscall(__NR_bpf, BPF_PROG_LOAD, &attr, sizeof(attr));
	ok = fd >= 0;
	printf("case=%s verified=%d errno=%d\n", name, ok, ok ? 0 : errno);
	if (ok != expect || (!ok && !strstr(log_buf, rejection))) {
		printf("STACK_POINTER_CALLER_LIFETIME_FAIL %s\n%s\n", name, log_buf);
		failures++;
	}
	if (ok)
		close(fd);
	return ok;
}

int main(void)
{
	load("ordinary_clear", 1, 0, 0,
	     "cannot spill pointers to stack into stack frame of the caller");
	load("invariant_clear", 1, 1, 1, "");
	load("invariant_escape", 0, 1, 0,
	     "stack pointer to returning frame remains in caller stack");
	if (failures)
		return 1;
	puts("STACK_POINTER_CALLER_LIFETIME_PASS");
	return 0;
}
