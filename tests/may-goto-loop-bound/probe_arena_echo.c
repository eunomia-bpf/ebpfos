// SPDX-License-Identifier: MIT
/* Does a BPF program's arena load/store see the user-space mmap of the
 * same arena (and vice versa)?
 *
 * Two trivial one-shot programs (no loops, no may_goto):
 *
 *   P1 user->kernel: user writes SENT1 to word 0; BPF loads *(arena+0),
 *                    stores it back to word 1, and exits.
 *   P2 kernel->user: BPF stores SENT2 to word 0; user reads word 0.
 *
 * Oracle widths are the point of the 2026-09-19 repair. BPF_PROG_TEST_RUN
 * exposes tattr.test.retval as 32 bits, so a 64-bit sentinel can never
 * match on that channel. The 64-bit oracle is the shared-memory word
 * (word 1 for P1, word 0 for P2); retval is compared only at its true
 * 32-bit width.
 *
 * Both programs build the arena address the way the verified walk probe
 * (probe_may_goto_walk.c) does: load the map, then overwrite the register
 * with an explicit LD_IMM64 BASE before addr_space_cast. Casting the
 * map-immediate value instead tests an address this probe never claimed to
 * exercise, which is what made the original result uninterpretable.
 */
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
static char log_buffer[65536];
static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

#define BASE (1UL << 44)
#define SENT1 0x1111111111111111UL
#define SENT2 0x2222222222222222UL

static int load_prog(struct bpf_insn *code, int n)
{
	union bpf_attr attr = {0};
	int fd;

	memset(&attr, 0, sizeof(attr));
	memset(log_buffer, 0, sizeof(log_buffer));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insn_cnt = n;
	attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer;
	attr.log_size = sizeof(log_buffer);
	attr.log_level = 1;
	fd = bpf(BPF_PROG_LOAD, &attr);
	if (fd < 0)
		printf("load errno=%d\n%s\n", errno, log_buffer);
	return fd;
}

int main(void)
{
	union bpf_attr attr = {0};
	struct bpf_insn p1[8], p2[10];
	unsigned long *mem;
	int map, n1 = 0, n2 = 0, fd1, fd2;
	union bpf_attr tattr;
	unsigned long v;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = BASE;
	map = bpf(BPF_MAP_CREATE, &attr);
	if (map < 0) { printf("map errno=%d\n", errno); return 1; }
	mem = mmap((void *)BASE, 4096, PROT_READ | PROT_WRITE,
		   MAP_SHARED | MAP_FIXED, map, 0);
	if (mem == MAP_FAILED) { printf("mmap errno=%d\n", errno); return 1; }

	/* P1: r1 = BASE ; r1 = addr_space_cast(r1) ; r0 = *(u64 *)(r1 + 0) ;
	 * *(u64 *)(r1 + 8) = r0 ; exit. retval carries the low 32 bits of the
	 * load, and the complete 64-bit value lands in word 1 for the user to
	 * compare. */
	p1[n1++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, map);
	p1[n1++] = I(0, 0, 0, 0, 0);
	p1[n1++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, (unsigned)BASE);
	p1[n1++] = I(0, 0, 0, 0, (unsigned)(BASE >> 32));
	p1[n1++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 1, BPF_ADDR_SPACE_CAST, 1);
	p1[n1++] = I(BPF_LDX|BPF_DW|BPF_MEM, 0, 1, 0, 0);
	p1[n1++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 0, 8, 0);
	p1[n1++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);

	/* P2: r1 = BASE ; r1 = addr_space_cast(r1) ; r2 = SENT2 ;
	 * *(u64 *)(r1 + 0) = r2 ; r0 = 0 ; exit.
	 * r0 is written because a syscall program may not exit with an
	 * unreadable R0 (`R0 !read_ok`); this probe judges P2 by the shared
	 * memory word, not by retval, so any defined r0 will do. */
	p2[n2++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, map);
	p2[n2++] = I(0, 0, 0, 0, 0);
	p2[n2++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, (unsigned)BASE);
	p2[n2++] = I(0, 0, 0, 0, (unsigned)(BASE >> 32));
	p2[n2++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 1, BPF_ADDR_SPACE_CAST, 1);
	p2[n2++] = I(BPF_LD|BPF_DW|BPF_IMM, 2, 0, 0, (unsigned)SENT2);
	p2[n2++] = I(0, 0, 0, 0, (unsigned)(SENT2 >> 32));
	p2[n2++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 2, 0, 0);
	p2[n2++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	p2[n2++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);

	/* user -> kernel. The 64-bit oracle is the word BPF stored back; retval
	 * is checked at 32 bits because that is the ABI's width. */
	mem[0] = SENT1;
	mem[1] = 0;
	fd1 = load_prog(p1, n1);
	if (fd1 < 0) { puts("ARENA_ECHO_PROBE_FAIL: P1 rejected"); return 1; }
	memset(&tattr, 0, sizeof(tattr));
	tattr.test.prog_fd = fd1;
	if (bpf(BPF_PROG_TEST_RUN, &tattr)) { puts("ARENA_ECHO_PROBE_FAIL: P1 run"); return 1; }
	v = tattr.test.retval;
	printf("user->kernel: sent=%lx read64=%lx retval32=%08x\n",
	       SENT1, mem[1], (unsigned)v);
	if (mem[1] != SENT1 || (unsigned)v != (unsigned)SENT1) {
		puts("ARENA_ECHO_PROBE_FAIL: BPF does not see user arena writes");
		return 1;
	}

	/* kernel -> user */
	mem[0] = 0;
	fd2 = load_prog(p2, n2);
	if (fd2 < 0) { puts("ARENA_ECHO_PROBE_FAIL: P2 rejected"); return 1; }
	memset(&tattr, 0, sizeof(tattr));
	tattr.test.prog_fd = fd2;
	if (bpf(BPF_PROG_TEST_RUN, &tattr)) { puts("ARENA_ECHO_PROBE_FAIL: P2 run"); return 1; }
	if (mem[0] != SENT2) {
		printf("kernel->user: sent=%lx read=%lx\n", SENT2, mem[0]);
		puts("ARENA_ECHO_PROBE_FAIL: user does not see BPF arena stores");
		return 1;
	}
	printf("kernel->user: sent=%lx read=%lx\n", SENT2, mem[0]);
	puts("ARENA_ECHO_PROBE_PASS");
	return 0;
}
