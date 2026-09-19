// SPDX-License-Identifier: MIT
#include <linux/bpf.h>

#define I(c, d, s, o, i) ((struct bpf_insn){ .code = (c), .dst_reg = (d), \
	.src_reg = (s), .off = (o), .imm = (i) })
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))

static char log_buf[65536];

static int bpf(int cmd, union bpf_attr *attr)
{
	return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

static int load(const char *name, struct bpf_insn *insns, int count,
		unsigned int flags, int expect_ok, const char *expect_log)
{
	union bpf_attr attr = { 0 };
	int fd;

	memset(log_buf, 0, sizeof(log_buf));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = flags;
	attr.insn_cnt = count;
	attr.insns = (unsigned long)insns;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buf;
	attr.log_size = sizeof(log_buf);
	attr.log_level = 1;
	fd = bpf(BPF_PROG_LOAD, &attr);
	printf("%s fd=%d errno=%d\n%s\n", name, fd, fd < 0 ? errno : 0,
	       log_buf);
	if ((fd >= 0) != expect_ok)
		return 1;
	if (expect_log && !strstr(log_buf, expect_log))
		return 1;
	if (fd >= 0)
		close(fd);
	return 0;
}

int main(void)
{
	struct bpf_insn invariant[] = {
		I(BPF_LDX | BPF_DW | BPF_MEM, 2, 1, 40, 0),
		I(BPF_JMP | BPF_JEQ | BPF_K, 2, 0, 1, 0),
		I(BPF_JMP | BPF_JA, 0, 0, -3, 0),
		I(BPF_ALU64 | BPF_MOV | BPF_K, 0, 0, 0, 0),
		I(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
	};
	struct bpf_insn unsafe_second[] = {
		I(BPF_ALU64 | BPF_MOV | BPF_K, 6, 0, 0, 0),
		I(BPF_JMP | BPF_JNE | BPF_K, 6, 0, 2, 0),
		I(BPF_ALU64 | BPF_MOV | BPF_K, 6, 0, 0, 1),
		I(BPF_JMP | BPF_JA, 0, 0, -3, 0),
		I(BPF_ALU64 | BPF_MOV | BPF_X, 2, 10, 0, 0),
		I(BPF_ALU64 | BPF_ADD | BPF_K, 2, 0, 0, -520),
		I(BPF_LDX | BPF_DW | BPF_MEM, 0, 2, 0, 0),
		I(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
	};

	if (load("component_invariant", invariant, ARRAY_SIZE(invariant),
		 BPF_F_EBPFOS_COMPONENT, 1, 0))
		return 1;
	if (load("ordinary_invariant", invariant, ARRAY_SIZE(invariant),
		 BPF_F_SLEEPABLE, 0,
		 "infinite loop detected"))
		return 1;
	if (load("component_unsafe_second", unsafe_second,
		 ARRAY_SIZE(unsafe_second), BPF_F_EBPFOS_COMPONENT, 0,
		 "invalid read from stack"))
		return 1;
	puts("VERIFIER_COMPONENT_INVARIANT_PASS");
	return 0;
}
