// SPDX-License-Identifier: MIT
/* Does a may_goto-bounded list-walk loop verify and execute upstream?
 *
 * The frontier loop (wake_up_var) is a pointer-chasing walk whose trip count the
 * verifier cannot prove, and it dies with "infinite loop detected" because two
 * iterated states compare equal. This probe asks the narrow question that
 * decides whether may_goto can bound it:
 *
 *   case A: a loop whose backedge is an ordinary conditional jump on a value
 *           the verifier cannot relate across iterations -> expected REJECT
 *           ("infinite loop detected")
 *   case B: the same loop with the backedge replaced by may_goto -> does it
 *           VERIFY, and does it EXECUTE to completion?
 *
 * The walk is over an arena-resident chain so the load through the iterated
 * pointer is a real typed load, matching the frontier's shape.
 */
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
static char log_buffer[65536];
static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

/* chain: node0 -> node1 -> node2 -> node3 -> node4 -> 0 (NULL terminator) */
#define NODES 5

static int load_case(int use_may_goto, int *out_fd, int *out_jited, unsigned long **out_mem, int *out_map)
{
	const unsigned long base = 1UL << 44;
	union bpf_attr attr = {0};
	struct bpf_insn code[32];
	struct bpf_prog_info info = {0};
	unsigned long *memory;
	int map, program, n = 0;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = base;
	map = bpf(BPF_MAP_CREATE, &attr);
	if (map < 0) { printf("map failed errno=%d\n", errno); return 1; }
	memory = mmap((void *)base, 4096, PROT_READ | PROT_WRITE,
		MAP_SHARED | MAP_FIXED, map, 0);
	if (memory == MAP_FAILED) { printf("mmap failed errno=%d\n", errno); return 1; }

	/* Chain head: the walk starts with r6 = base, so word 0 must point at
	 * node 0 (base + 16). Node i lives at base + 16*(i+1); its first word
	 * points at node i+1, and the last node's first word is 0 (walk ends). */
	memory[0] = base + 16;
	for (int i = 0; i < NODES; i++) {
		unsigned long self = base + 16 * (i + 1);
		memory[(i + 1) * 2] = (i + 1 < NODES) ? self + 16 : 0;
		memory[(i + 1) * 2 + 1] = 0;
	}
	/* r0 counter of visited nodes, stored back at base+8 for the test to read */
	memory[1] = 0;

	/* r1 = arena base (via PSEUDO_MAP_FD) */
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, map);
	code[n++] = I(0,0,0,0,0);
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, (unsigned int)base);
	code[n++] = I(0,0,0,0, base >> 32);
	/* r1 = addr_space_cast(r1, 0, 1) -> PTR_TO_ARENA */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 1, BPF_ADDR_SPACE_CAST, 1);
	/* r6 = r1 (walk cursor, PTR_TO_ARENA, callee-saved reg)
	 * r7 = 0 (visited count) */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 1, 0, 0);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 7, 0, 0, 0);
	/* loop header at instruction index n (call it L): */
	int L = n;
	/* r2 = *(u64 *)(r6 +0)   ; next pointer word */
	code[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 2, 6, 0, 0);
	/* r7 += 1 */
	code[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 7, 0, 0, 1);
	/* if r2 == 0 goto end */
	int jz = n;
	int mg_tramp = -1;
	code[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 2, 0, 0, 0);
	/* r6 = r2 ; the walk cursor becomes the loaded pointer.
	 * NOTE: r2 is a scalar here because the load from an arena pointer of a
	 * pointer word yields a scalar under the upstream rules; that is the
	 * same shape as the frontier's %18 = load ptr, ptr %17. */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 2, 0, 0);
	/* r6 = addr_space_cast(r6, 0, 1) so the next load is typed */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 6, BPF_ADDR_SPACE_CAST, 1);
	/* The canonical may_goto loop idiom is a FORWARD break-out guard
	 * followed by the real backedge:
	 *   L:  <body>
	 *       may_goto END      ; if the loop budget is exhausted, jump to END
	 *       goto L            ; otherwise iterate
	 *   END:
	 * (fixups.c:1975-1990 lowers may_goto to: AX=*(fp+slot); if AX==0 goto
	 * target; AX-=1; *(fp+slot)=AX; fallthrough.)
	 */
	if (use_may_goto) {
		int mg = n;
		/* may_goto T : when the budget is exhausted, jump to the END
		 * trampoline; otherwise fall through to the real backedge. */
		code[n++] = I(BPF_JMP|BPF_JCOND, 0, BPF_MAY_GOTO, 0 /* set below */, 0);
		/* real backedge -> loop header. The offset must be computed from
		 * the index this instruction will occupy: `L - (n + 1)` inside the
		 * push reads n unsequenced against the increment, and this
		 * toolchain increments first, so it targets L - 1 (the r7 = 0
		 * initialisation) and resets the visit counter every iteration. */
		int backedge = n;
		code[n++] = I(BPF_JMP|BPF_JA, 0, 0, L - (backedge + 1), 0);
		/* END trampoline: one plain jump to the store/exit tail, so the
		 * may_goto target is never the middle of an LDDW. */
		int tramp = n;
		code[n++] = I(BPF_JMP|BPF_JA, 0, 0, 0 /* set below */, 0);
		code[mg].off = tramp - (mg + 1); /* target = tramp (idx+1+off) */
		mg_tramp = tramp;
	} else {
		int backedge = n;
		code[n++] = I(BPF_JMP|BPF_JA, 0, 0, L - (backedge + 1), 0);
	}
	/* end: store r7 to base+8 and return it */
	code[jz].off = n - (jz + 1);
	if (mg_tramp >= 0)
		code[mg_tramp].off = n - (mg_tramp + 1);
	int end = n;
	/* r1 = base + 8 : reload base and add 8 */
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, map);
	code[n++] = I(0,0,0,0,0);
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, (unsigned int)base);
	code[n++] = I(0,0,0,0, base >> 32);
	code[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 1, 0, 0, 8);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 1, BPF_ADDR_SPACE_CAST, 1);
	code[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 7, 0, 0);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 0, 7, 0, 0);
	code[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	(void)end;

	memset(&attr,0,sizeof(attr));
	memset(log_buffer,0,sizeof(log_buffer));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insn_cnt = n; attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer;
	attr.log_size = sizeof(log_buffer); attr.log_level = 1;
	program = bpf(BPF_PROG_LOAD, &attr);
	printf("case may_goto=%d load_fd=%d errno=%d\n",
	       use_may_goto, program, program < 0 ? errno : 0);
	printf("--- verifier log ---\n%s\n--- end log ---\n", log_buffer);
	*out_fd = program;
	*out_jited = 0;
	if (program >= 0) {
		memset(&attr,0,sizeof(attr)); attr.info.bpf_fd = program;
		attr.info.info_len = sizeof(info); attr.info.info = (unsigned long)&info;
		if (bpf(BPF_OBJ_GET_INFO_BY_FD,&attr)) { printf("info failed\n"); return 1; }
		*out_jited = info.jited_prog_len;
		printf("upstream_jited_bytes=%u\n", info.jited_prog_len);
	}
	/* Keep the memory mapping so main() can read the visited count after a
	 * test run. Return the mapping through out param. */
	*out_mem = memory;
	*out_map = map;
	return 0;
}

int main(void)
{
	int fd_a = -1, fd_b = -1, jited_a = 0, jited_b = 0;
	unsigned long *mem_a = 0, *mem_b = 0;
	int map_a = -1, map_b = -1;
	union bpf_attr tattr = {0};
	unsigned int retval = 0;

	/* Case B first, on a fresh fd table, and test-run it before anything
	 * else touches the fd table. */
	if (load_case(1, &fd_b, &jited_b, &mem_b, &map_b)) return 1;
	printf("B_verified=%d B_jited=%d\n", fd_b >= 0, jited_b);
	if (fd_b < 0) { puts("MAY_GOTO_PROBE_FAIL: case B rejected"); return 1; }
	if (!jited_b) { puts("MAY_GOTO_PROBE_FAIL: case B has no jited bytes"); return 1; }

	/* Execute case B: the runtime counter must terminate the walk, visiting
	 * every node exactly once. mem_b[1] is the count stored by the program. */
	printf("arena head=%lx node0=%lx node1=%lx count_slot=%lu\n",
	       mem_b[0], mem_b[2], mem_b[4], mem_b[1]);
	memset(&tattr, 0, sizeof(tattr));
	tattr.test.prog_fd = fd_b;
	if (bpf(BPF_PROG_TEST_RUN, &tattr)) {
		printf("B test-run failed errno=%d\n", errno);
		puts("MAY_GOTO_PROBE_FAIL: case B did not execute");
		return 1;
	}
	/* The walk must run to its natural NULL terminator and visit the whole
	 * chain. The counter is incremented once per body execution, so a
	 * complete traversal of the NODES-node chain plus the terminating
	 * iteration reads NODES + 1. This is a runtime property, not a
	 * convention check: a backedge that lands on the counter's
	 * initialisation (L - 1 rather than L) resets it every iteration and
	 * reports 1, which is how this probe previously mis-measured. */
	retval = tattr.test.retval;
	printf("B retval=%u visited=%lu expected=%d\n",
	       retval, mem_b[1], NODES + 1);
	if (retval != NODES + 1 || mem_b[1] != NODES + 1) {
		printf("MAY_GOTO_PROBE_FAIL: walk incomplete "
		       "(retval=%u visited=%lu expected=%d)\n",
		       retval, mem_b[1], NODES + 1);
		return 1;
	}

	/* Case A: the same walk with an ordinary backedge, expected REJECTED. */
	if (load_case(0, &fd_a, &jited_a, &mem_a, &map_a)) return 1;
	printf("A_verified=%d A_jited=%d\n", fd_a >= 0, jited_a);
	if (fd_a >= 0) { puts("MAY_GOTO_PROBE_FAIL: case A unexpectedly verified"); return 1; }
	puts("MAY_GOTO_BOUND_PROBE_PASS");
	return 0;
}
