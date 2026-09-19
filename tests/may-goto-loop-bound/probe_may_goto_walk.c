// SPDX-License-Identifier: MIT
/* Does a may_goto-bounded pointer-chasing walk preserve a *long* list
 * traversal, and what does the time-slice exit do to a walk that has no
 * natural terminator?
 *
 * probe_may_goto.c established the verifier half (case A ordinary backedge
 * REJECTed, case B may_goto guard VERIFYs) but only ever reported jited
 * bytes for a 5-node chain -- it never asserted that a natural walk
 * actually completes. This probe runs real walks and answers the two
 * execution-semantics questions the 5-node chain could not:
 *
 *   natural walk: a walk over a NULL-terminated chain of N nodes completes
 *                 with count == N+1 (every node reached; the +1 is the final
 *                 NULL-terminator load) -- the "preserve complete wait-queue
 *                 traversal" claim. The may_goto backstop (0xffff counter
 *                 refreshed on the 250 ms time slice) never fires for a
 *                 walk of N+1 << 0xffff iterations.
 *   cyclic walk: a chain whose last node points back to node0 has no NULL
 *                 terminator, so the only exit is the may_goto time slice --
 *                 the program must TERMINATE at the slice (no hang) and the
 *                 visited count must exceed the 0xffff counter period,
 *                 proving completed work is preserved, not discarded.
 *
 * The program is identical across all cases (it is data-driven, not
 * trip-count-dependent; the verifier unbounds-checks arena loads so the
 * walk verifies in O(1) states). Only the arena data and the assertion
 * differ. The walk is arena-resident so the load through the iterated
 * pointer is a real typed load, matching wake_up_var's shape.
 *
 * Layout: r6 starts at the arena base (word 0, a dedicated head word that
 * holds node0's address). Node i lives at BASE+16*(i+1), its pointer word
 * first. The visited count lives in word 1 (BASE+8), clear of the node
 * data. The walk chases head -> node0 -> ... and stops when a node's
 * pointer word is 0 (natural) or forever (cyclic).
 */
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
static char log_buffer[65536];
static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

/* The user arena base must be page-aligned and below the 4 GiB 32-bit
 * boundary that arena_get_unmapped_area requires for map_extra. 1<<44 works.
 * max_entries is in PAGES; the mmap length must equal the full arena range. */
#define BASE (1UL << 44)
#define N 200000
#define ARENA_PAGES ((16 * N + 4096) / 4096)

static int walk_fd = -1, walk_jited = 0;
static unsigned long *walk_mem = 0;

/* Load the single may_goto walk program over the shared arena. Mirrors the
 * verified 5-node encoding in probe_may_goto.c exactly:
 *
 *   r1 = addr_space_cast(map, 0, 1)        -> PTR_TO_ARENA (points at word0)
 *   r6 = r1                                 ; walk cursor = the head word
 *   r7 = 0                                  ; visited count
 *   L: r2 = *(u64 *)(r6 + 0)               ; next pointer word (typed load)
 *      r7 += 1
 *      if r2 == 0 goto END
 *      r6 = r2 ; r6 = addr_space_cast(r6, 0, 1)   ; re-type the next node
 *      may_goto END                        ; forward break-out guard
 *      goto L
 *   END: *(u64 *)(BASE+8) = r7 ; r0 = r7 ; exit
 */
static int load_walk(void)
{
	union bpf_attr attr = {0};
	struct bpf_insn code[32];
	struct bpf_prog_info info = {0};
	unsigned long arena_len = ARENA_PAGES * 4096;
	int map, program, n = 0;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = ARENA_PAGES;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = BASE;
	map = bpf(BPF_MAP_CREATE, &attr);
	if (map < 0) { printf("map failed errno=%d\n", errno); return 1; }
	/* The mmap length must equal the full arena range (arena.c:456-461). */
	unsigned long *memory =
		mmap((void *)BASE, arena_len, PROT_READ | PROT_WRITE,
		     MAP_SHARED | MAP_FIXED, map, 0);
	if (memory == MAP_FAILED) { printf("mmap failed errno=%d\n", errno); return 1; }

	/* r1 = arena base (via PSEUDO_MAP_FD) */
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, map);
	code[n++] = I(0,0,0,0,0);
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, (unsigned int)BASE);
	code[n++] = I(0,0,0,0, BASE >> 32);
	/* r1 = addr_space_cast(r1, 0, 1) -> PTR_TO_ARENA */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 1, BPF_ADDR_SPACE_CAST, 1);
	/* r6 = r1 (walk cursor = head word, PTR_TO_ARENA) ; r7 = 0 */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 1, 0, 0);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 7, 0, 0, 0);
	/* loop header L: */
	int L = n;
	/* r2 = *(u64 *)(r6 + 0) : next pointer word */
	code[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 2, 6, 0, 0);
	/* r7 += 1 */
	code[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 7, 0, 0, 1);
	/* if r2 == 0 goto END */
	int jz = n;
	code[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 2, 0, 0, 0);
	/* r6 = r2 ; r6 = addr_space_cast(r6, 0, 1) (two steps, as verified) */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 2, 0, 0);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 6, BPF_ADDR_SPACE_CAST, 1);
	/* Canonical may_goto loop idiom: a FORWARD break-out guard followed
	 * by the real backedge (probe_may_goto.c can_loop).
	 *   L: <body>
	 *      may_goto END   ; budget exhausted -> jump to the store/exit tail
	 *      goto L          ; otherwise iterate
	 *   END:
	 * fixups.c:1938-1973 lowers may_goto to: AX=*(fp+slot); if AX==0 goto
	 * target; AX-=1; *(fp+slot)=AX; fallthrough. x86 refreshes the count
	 * each 250 ms slice (arch_bpf_timed_may_goto) against a fixed
	 * deadline. */
	int mg = n;
	code[n++] = I(BPF_JMP|BPF_JCOND, 0, BPF_MAY_GOTO, 0, 0);
	/* real backedge -> loop header. The offset must come from the index
	 * this instruction occupies: `L - (n + 1)` inside the push reads n
	 * unsequenced against the increment, and this toolchain increments
	 * first, so it targets L - 1 (the count initialisation) and resets the
	 * visited counter every iteration. */
	int backedge = n;
	code[n++] = I(BPF_JMP|BPF_JA, 0, 0, L - (backedge + 1), 0);
	/* END trampoline: one plain jump to the store/exit tail, so the
	 * may_goto target is never the middle of an LDDW. */
	int tramp = n;
	code[n++] = I(BPF_JMP|BPF_JA, 0, 0, 0, 0);
	code[mg].off = tramp - (mg + 1);
	/* END tail: reload base, +8, cast, store r7, return r7, exit */
	code[jz].off = n - (jz + 1);
	code[tramp].off = n - (tramp + 1);
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, map);
	code[n++] = I(0,0,0,0,0);
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, (unsigned int)BASE);
	code[n++] = I(0,0,0,0, BASE >> 32);
	code[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 1, 0, 0, 8);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 1, BPF_ADDR_SPACE_CAST, 1);
	code[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 7, 0, 0);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 0, 7, 0, 0);
	code[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);

	memset(&attr,0,sizeof(attr));
	memset(log_buffer,0,sizeof(log_buffer));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insn_cnt = n; attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer;
	attr.log_size = sizeof(log_buffer); attr.log_level = 1;
	program = bpf(BPF_PROG_LOAD, &attr);
	printf("walk load_fd=%d errno=%d\n", program, program < 0 ? errno : 0);
	if (program < 0) { printf("%s", log_buffer); return 1; }
	memset(&attr,0,sizeof(attr)); attr.info.bpf_fd = program;
	attr.info.info_len = sizeof(info); attr.info.info = (unsigned long)&info;
	if (bpf(BPF_OBJ_GET_INFO_BY_FD,&attr)) { printf("info failed\n"); return 1; }
	walk_fd = program;
	walk_jited = info.jited_prog_len;
	walk_mem = memory;
	printf("upstream_jited_bytes=%u\n", info.jited_prog_len);
	return 0;
}

static int test_run(int fd, unsigned int *out_retval)
{
	union bpf_attr tattr = {0};
	memset(&tattr, 0, sizeof(tattr));
	tattr.test.prog_fd = fd;
	if (bpf(BPF_PROG_TEST_RUN, &tattr))
		return -1;
	*out_retval = tattr.test.retval;
	return 0;
}

/* Build a natural chain of `cnt` nodes (node cnt-1's pointer word = 0). */
static void set_natural(int cnt)
{
	unsigned long *m = walk_mem;
	int i;
	m[0] = BASE + 16;                    /* head word -> node0 */
	for (i = 0; i < cnt; i++) {
		unsigned long self = BASE + 16 * (i + 1);
		m[(i + 1) * 2]     = (i + 1 < cnt) ? self + 16 : 0;
		m[(i + 1) * 2 + 1] = 0;
	}
	m[1] = 0;                            /* count slot */
}

int main(void)
{
	unsigned int retval = 0;

	if (load_walk()) { puts("MAY_GOTO_WALK_PROBE_FAIL: walk did not verify"); return 1; }
	if (!walk_jited)  { puts("MAY_GOTO_WALK_PROBE_FAIL: walk has no jited bytes"); return 1; }

	/* 2-node natural chain: the walk reads head, node0, node1(=0) -> 3
	 * pointer words, so the count must equal 3. This is the small-case
	 * sanity check that pins the exact count semantics (N+1) before the
	 * long case. */
	set_natural(2);
	if (test_run(walk_fd, &retval)) { puts("MAY_GOTO_WALK_PROBE_FAIL: 2-node run failed"); return 1; }
	printf("n2 retval=%u count=%lu\n", retval, walk_mem[1]);
	if (retval != 3 || walk_mem[1] != 3) {
		printf("MAY_GOTO_WALK_PROBE_FAIL: 2-node walk wrong (count=%lu expected=3)\n", walk_mem[1]);
		return 1;
	}

	/* N-node natural chain: long traversal must complete with count ==
	 * N+1 (every node reached, plus the NULL-terminator load). This is
	 * the "preserve complete wait-queue traversal" claim for a
	 * list-progress workload. */
	set_natural(N);
	if (test_run(walk_fd, &retval)) { puts("MAY_GOTO_WALK_PROBE_FAIL: long run failed"); return 1; }
	printf("n_long retval=%u count=%lu N=%d\n", retval, walk_mem[1], N);
	if (retval != (unsigned)(N + 1) || walk_mem[1] != (unsigned long)(N + 1)) {
		printf("MAY_GOTO_WALK_PROBE_FAIL: long walk incomplete (count=%lu expected=%d)\n",
		       walk_mem[1], N + 1);
		return 1;
	}

	/* Cyclic: close the cycle (node N-1 -> node0), so there is no NULL
	 * terminator and the only exit is the may_goto time slice. The
	 * program must TERMINATE at the slice (no hang -> test_run returns)
	 * and the visited count must exceed the 0xffff counter period, which
	 * shows the counter was refreshed across slices and that completed
	 * work is preserved (the count reflects the nodes visited), not
	 * discarded. */
	set_natural(N);
	walk_mem[(N - 1 + 1) * 2] = BASE + 16;  /* node N-1 -> node0 */
	walk_mem[1] = 0;
	if (test_run(walk_fd, &retval)) { puts("MAY_GOTO_WALK_PROBE_FAIL: cyclic run did not terminate"); return 1; }
	printf("n_cyc retval=%u count=%lu (slice-bounded, informational)\n", retval, walk_mem[1]);
	if (walk_mem[1] <= 0xffffUL) {
		printf("MAY_GOTO_WALK_PROBE_FAIL: cyclic walk did not cross the counter period (count=%lu)\n",
		       walk_mem[1]);
		return 1;
	}

	printf("MAY_GOTO_WALK_PROBE_PASS\n");
	return 0;
}
