// SPDX-License-Identifier: MIT
/* Pointer and lifetime obligations around the wake_up_var loop shape.
 *
 * The frontier loop (wake_up_var -> __wake_up_common) is an arena-resident list
 * walk rejected by the pinned verifier with "infinite loop detected" on a state
 * that has already converged. Before a generic loop-invariant acceptance is
 * added to states.c, two questions need real answers:
 *
 *   1. does that loop have an unmet POINTER/LIFETIME obligation, or is its only
 *      missing fact termination?  (cases WILD, WALK, WALK_MG)
 *   2. would accepting such a loop license anything unsafe?  (cases STACK_GROW,
 *      MAPVAL_GROW, MAPVAL_UNTRUSTED, REF_LEAK, UAF_SECOND_ITER)
 *
 * Every case states its expected verdict, so the same binary is a regression
 * test for a patched verifier: the negatives must stay REJECTED, and they must
 * stay rejected for a memory-safety reason, not for "infinite loop detected".
 */
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
#define ARENA_BASE (1UL << 44)
#define WILD_OFF   (16UL << 20)	/* inside the 4G arena window, never mmapped */
#define NODES 5
#define VALUE_SIZE 64
#define IMPL_FLAGS (BPF_F_SLEEPABLE | BPF_F_EBPFOS_INVARIANTS)

/* IMPL_FLAGS on a kernel that predates BPF_F_EBPFOS_INVARIANTS is rejected at
 * load time, which would make every invariant-mode case look like a result.
 * impl_flags falls back to plain sleepable there, and invariant_mode says
 * whether the invariant-mode positives can be asserted at all. */
static int impl_flags = IMPL_FLAGS;
static int invariant_mode = 1;
/* 0 means BPF_PROG_TYPE_SYSCALL; set to check the flag's program-type gate. */
static int prog_type_override;

static char log_buffer[1 << 20];
static int failures;
static int skipped_runs;

/* BPF_PROG_TEST_RUN lives behind CONFIG_NET. On a kernel built without it the
 * syscall returns ENOTSUPP, which is a configuration fact, not a result: the
 * verification half of every case still applies. */
static int test_run_unsupported(const char *name)
{
	if (errno != 524)
		return 0;
	printf("%s: BPF_PROG_TEST_RUN unsupported (CONFIG_NET off), execution skipped\n", name);
	skipped_runs++;
	return 1;
}

static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

/* r<reg> = arena base, as PTR_TO_ARENA. The first LDDW is what binds the arena
 * map into prog->aux->arena; the second overwrites the register with the user
 * base address, which the cast turns into an arena pointer. */
static int emit_arena_base(struct bpf_insn *c, int n, int arena_fd, int reg)
{
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, reg, BPF_PSEUDO_MAP_FD, 0, arena_fd);
	c[n++] = I(0,0,0,0,0);
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, reg, 0, 0, (unsigned int)ARENA_BASE);
	c[n++] = I(0,0,0,0, ARENA_BASE >> 32);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, reg, reg, BPF_ADDR_SPACE_CAST, 1);
	return n;
}

/* The verifier prints its rejection reason just above the "processed ... insns"
 * footer, so report the last three lines with the newlines shown as " | ". */
static const char *last_log_lines(void)
{
	static char line[400];
	int end = strlen(log_buffer), start, i, lines = 0;

	while (end > 0 && log_buffer[end - 1] == '\n')
		end--;
	start = end;
	while (start > 0 && lines < 3) {
		if (log_buffer[start - 1] == '\n' && ++lines == 3)
			break;
		start--;
	}
	for (i = 0; start + i < end && i < 390; i++)
		line[i] = log_buffer[start + i] == '\n' ? '|' : log_buffer[start + i];
	line[i] = 0;
	return line;
}

/* Loads the program, prints the verdict and the last diagnostic line, and
 * checks it against the expectation. Returns the fd (or -1). */
static int load_case(const char *name, struct bpf_insn *code, int n,
		     unsigned int flags, int expect_ok)
{
	union bpf_attr attr = {0};
	int program;

	memset(log_buffer, 0, sizeof(log_buffer));
	attr.prog_type = prog_type_override ? (unsigned)prog_type_override
					    : (unsigned)BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = flags;
	attr.insn_cnt = n;
	attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer;
	attr.log_size = sizeof(log_buffer);
	attr.log_level = 1;
	program = bpf(BPF_PROG_LOAD, &attr);
	printf("case=%-18s verified=%d errno=%d reason=\"%s\"\n",
	       name, program >= 0, program < 0 ? errno : 0,
	       program >= 0 ? "" : last_log_lines());
	if ((program >= 0) != !!expect_ok) {
		printf("POINTER_LIFETIME_FAIL: %s expected %s\n", name,
		       expect_ok ? "VERIFIED" : "REJECTED");
		printf("--- %s verifier log ---\n%s\n--- end log ---\n", name, log_buffer);
		failures++;
	}
	return program;
}

static void require_reject_reason(const char *name, const char *reason)
{
	if (strstr(log_buffer, reason))
		return;
	printf("POINTER_LIFETIME_FAIL: %s missing rejection reason %s\n",
	       name, reason);
	printf("--- %s verifier log ---\n%s\n--- end log ---\n", name,
	       log_buffer);
	failures++;
}

/* ---- case WILD: an arbitrary arena offset is dereferenced ---------------- *
 * This is the "the next pointer is garbage / the node was freed" case for an
 * arena-resident walk. The verifier imposes no bound; the JIT's exception fixup
 * is what contains it. The program stores a sentinel AFTER the faulting access
 * so that surviving the fault is observable from the test side. */
static int build_wild(struct bpf_insn *c, int arena_fd)
{
	int n = 0;
	n = emit_arena_base(c, n, arena_fd, 6);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 6, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 1, 0, 0, WILD_OFF);
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 2, 1, 0, 0);		/* faulting load  */
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 2, 8, 0);		/* faulting store */
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 6, 2, 16, 0);	/* what the load gave */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 3, 0, 0, 0x5afe);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 6, 3, 24, 0);	/* survived sentinel */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

/* ---- the wake_up_var walk shape ----------------------------------------- *
 *   r6 = cursor (PTR_TO_ARENA), r7 = visited counter
 *   L: r2 = *(u64 *)(r6 + 0)      the loop-carried progress load
 *      if r2 == 0 goto END
 *      r6 = addr_space_cast(r2, 0, 1)
 *      <body variant>
 *      [may_goto END]
 *      goto L
 * variant 0: nothing          1: walking stack store
 * variant 2: walking map-value store   3: map-value store at an untrusted offset
 * variant 4: a helper call and a conditional exit on its result, which is the
 *            frontier loop's actual shape (the projected curr->func call at
 *            insn 64856 and the "ret < 0" exit at 64857)
 */
static int build_walk(struct bpf_insn *c, int arena_fd, int array_fd,
		      int use_may_goto, int variant)
{
	int n = 0, L, jz, mg = -1, tramp = -1, lookup_null = -1, call_exit = -1;

	n = emit_arena_base(c, n, arena_fd, 6);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 7, 6, 0, 0);	/* r7 = arena base */
	if (variant == 1) {					/* r8 = stack cursor */
		c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 8, 10, 0, 0);
	} else if (variant == 2 || variant == 3) {		/* r9 = map value */
		c[n++] = I(BPF_ST|BPF_W|BPF_MEM, 10, 0, -4, 0);
		c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, array_fd);
		c[n++] = I(0,0,0,0,0);
		c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 2, 10, 0, 0);
		c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 2, 0, 0, -4);
		c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_map_lookup_elem);
		lookup_null = n;
		c[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 0, 0, 0, 0);
		c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 9, 0, 0, 0);
	}
	L = n;
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 2, 6, 0, 0);	/* the progress load */
	/* visit counter kept in the arena, so no register changes across the
	 * backedge -- this is what makes the loop-head state converge, which is
	 * the frontier loop's shape (wake_up_var reloads flags/next/func and
	 * carries nothing else). */
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 3, 7, 8, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 3, 0, 0, 1);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 7, 3, 8, 0);
	jz = n;
	c[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 2, 0, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 2, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 6, BPF_ADDR_SPACE_CAST, 1);
	if (variant == 1) {
		c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 8, 0, 0, -8);
		c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 8, 2, 0, 0);
	} else if (variant == 2) {
		c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 9, 0, 0, 8);
		c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 9, 2, 0, 0);
	} else if (variant == 4) {
		c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ktime_get_ns);
		call_exit = n;
		c[n++] = I(BPF_JMP32|BPF_JSLT|BPF_K, 0, 0, 0, 0);
	} else if (variant == 3) {
		/* the word loaded out of the arena used as a map-value offset */
		c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 9, 0, 0);
		c[n++] = I(BPF_ALU64|BPF_ADD|BPF_X, 1, 2, 0, 0);
		c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 2, 0, 0);
	}
	if (use_may_goto) {
		mg = n;
		c[n++] = I(BPF_JMP|BPF_JCOND, 0, BPF_MAY_GOTO, 0, 0);
		c[n] = I(BPF_JMP|BPF_JA, 0, 0, L - (n + 1), 0);
		n++;
		tramp = n;
		c[n++] = I(BPF_JMP|BPF_JA, 0, 0, 0, 0);
		c[mg].off = tramp - (mg + 1);
	} else {
		c[n] = I(BPF_JMP|BPF_JA, 0, 0, L - (n + 1), 0);
		n++;
	}
	c[jz].off = n - (jz + 1);
	if (tramp >= 0)
		c[tramp].off = n - (tramp + 1);
	if (lookup_null >= 0)
		c[lookup_null].off = n - (lookup_null + 1);
	if (call_exit >= 0)
		c[call_exit].off = n - (call_exit + 1);
	/* tail: the visited count already lives at arena base + 8 */
	n = emit_arena_base(c, n, arena_fd, 1);
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 0, 1, 8, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

/* ---- case REF_LEAK: a reference acquired inside a bounded loop and never
 * released. The loop terminates (may_goto), so a nontermination rejection is
 * not what keeps this out. */
static int build_ref_leak(struct bpf_insn *c, int ringbuf_fd)
{
	int n = 0, L, jz, mg, tramp;

	L = n;
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, ringbuf_fd);
	c[n++] = I(0,0,0,0,0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 2, 0, 0, 8);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 3, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ringbuf_reserve);
	jz = n;
	c[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_ST|BPF_DW|BPF_MEM, 0, 0, 0, 1);	/* use it, never submit */
	mg = n;
	c[n++] = I(BPF_JMP|BPF_JCOND, 0, BPF_MAY_GOTO, 0, 0);
	c[n] = I(BPF_JMP|BPF_JA, 0, 0, L - (n + 1), 0);
	n++;
	tramp = n;
	c[n++] = I(BPF_JMP|BPF_JA, 0, 0, 0, 0);
	c[mg].off = tramp - (mg + 1);
	c[jz].off = n - (jz + 1);
	c[tramp].off = n - (tramp + 1);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

/* ---- case UAF_SECOND_ITER: the pointer is valid on the first iteration and
 * is used again after its release on the second. The loop is may_goto-bounded,
 * so only the lifetime fact can reject it. */
static int build_uaf_second_iteration(struct bpf_insn *c, int ringbuf_fd)
{
	int n = 0, L, jz, mg, tramp;

	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, ringbuf_fd);
	c[n++] = I(0,0,0,0,0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 2, 0, 0, 8);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 3, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ringbuf_reserve);
	jz = n;
	c[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 0, 0, 0);
	L = n;
	c[n++] = I(BPF_ST|BPF_DW|BPF_MEM, 6, 0, 0, 1);	/* safe once, UAF later */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 6, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 2, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ringbuf_submit);
	mg = n;
	c[n++] = I(BPF_JMP|BPF_JCOND, 0, BPF_MAY_GOTO, 0, 0);
	c[n] = I(BPF_JMP|BPF_JA, 0, 0, L - (n + 1), 0);
	n++;
	tramp = n;
	c[n++] = I(BPF_JMP|BPF_JA, 0, 0, 0, 0);
	c[mg].off = tramp - (mg + 1);
	c[jz].off = n - (jz + 1);
	c[tramp].off = n - (tramp + 1);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

/* A cached loop header initially sees r7=-16. One path uses it for a valid
 * stack write and closes the invariant backedge; another changes it to -520
 * before returning to the same header. SCC precision/liveness propagation
 * must keep r7 relevant, explore the changed state, and reject its later use.
 */
static int build_precision_second_iteration(struct bpf_insn *c)
{
	int n = 0, L, change;

	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 7, 0, 0, -16);
	L = n;
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 6, 1, 40, 0);
	change = n;
	c[n++] = I(BPF_JMP|BPF_JNE|BPF_K, 6, 0, 0, 42);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 2, 10, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_X, 2, 7, 0, 0);
	c[n++] = I(BPF_ST|BPF_DW|BPF_MEM, 2, 0, 0, 0);
	c[n] = I(BPF_JMP|BPF_JA, 0, 0, L - (n + 1), 0);
	n++;
	c[change].off = n - (change + 1);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 7, 0, 0, -520);
	c[n] = I(BPF_JMP|BPF_JA, 0, 0, L - (n + 1), 0);
	n++;
	return n;
}

/* ---- case INDIRECT_CALL: the faithful lowering of the erased callback -----
 * The frontier loop's only call is `curr->func(curr, ...)`, which the packer
 * replaces with a helper call. This asks what the kernel says about the
 * canonical form itself: a callx through a register loaded out of the arena. */
static int build_indirect_call(struct bpf_insn *c, int arena_fd)
{
	int n = 0;

	n = emit_arena_base(c, n, arena_fd, 6);
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 5, 6, 0, 0);	/* r5 = arena word */
	c[n++] = I(0x8d, 5, 0, 0, 0);			/* callx r5 */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

/* ---- case SPIN_LOCK: the other operation the projection removes ---------- */
static int build_spin_lock(struct bpf_insn *c, int array_fd)
{
	int n = 0, jz;

	c[n++] = I(BPF_ST|BPF_W|BPF_MEM, 10, 0, -4, 0);
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, array_fd);
	c[n++] = I(0,0,0,0,0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 2, 10, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 2, 0, 0, -4);
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_map_lookup_elem);
	jz = n;
	c[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_spin_lock);
	c[jz].off = n - (jz + 1);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

static unsigned long *setup_arena(int *out_fd)
{
	union bpf_attr attr = {0};
	unsigned long *memory;
	int map, i;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map = bpf(BPF_MAP_CREATE, &attr);
	if (map < 0) { printf("arena create failed errno=%d\n", errno); return 0; }
	memory = mmap((void *)ARENA_BASE, 4096, PROT_READ | PROT_WRITE,
		      MAP_SHARED | MAP_FIXED, map, 0);
	if (memory == MAP_FAILED) { printf("arena mmap failed errno=%d\n", errno); return 0; }
	memory[0] = ARENA_BASE + 32;	/* head -> node 0 */
	memory[1] = 0;			/* visited count slot */
	memory[2] = 0;			/* wild-load result slot */
	memory[3] = 0;			/* wild-access survived sentinel */
	for (i = 0; i < NODES; i++) {
		unsigned long self = ARENA_BASE + 32 + 16 * i;
		memory[4 + i * 2] = (i + 1 < NODES) ? self + 16 : 0;
		memory[5 + i * 2] = 0;
	}
	*out_fd = map;
	return memory;
}

int main(void)
{
	struct bpf_insn code[96];
	union bpf_attr attr;
	unsigned long *arena;
	int arena_fd = -1, array_fd, ringbuf_fd, fd, n;

	arena = setup_arena(&arena_fd);
	if (!arena) return 1;
	memset(&attr, 0, sizeof(attr));
	attr.map_type = BPF_MAP_TYPE_ARRAY;
	attr.key_size = 4;
	attr.value_size = VALUE_SIZE;
	attr.max_entries = 1;
	array_fd = bpf(BPF_MAP_CREATE, &attr);
	memset(&attr, 0, sizeof(attr));
	attr.map_type = BPF_MAP_TYPE_RINGBUF;
	attr.max_entries = 4096;
	ringbuf_fd = bpf(BPF_MAP_CREATE, &attr);
	printf("arena_fd=%d array_fd=%d ringbuf_fd=%d\n", arena_fd, array_fd, ringbuf_fd);
	code[0] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	code[1] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	memset(&attr, 0, sizeof(attr));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = IMPL_FLAGS;
	attr.insn_cnt = 2;
	attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	fd = bpf(BPF_PROG_LOAD, &attr);
	if (fd < 0) {
		invariant_mode = 0;
		impl_flags = BPF_F_SLEEPABLE;
		printf("invariant_mode unsupported by this kernel (errno=%d); "
		       "the negatives run in ordinary mode\n", errno);
	} else {
		printf("invariant_mode=1\n");
	}
	if (array_fd < 0 || ringbuf_fd < 0) { printf("map create failed errno=%d\n", errno); return 1; }

	/* 1. an arbitrary arena address is verifiable, and executing it survives */
	n = build_wild(code, arena_fd);
	fd = load_case("WILD", code, n, BPF_F_SLEEPABLE, 1);
	if (fd >= 0) {
		memset(&attr, 0, sizeof(attr));
		attr.test.prog_fd = fd;
		if (bpf(BPF_PROG_TEST_RUN, &attr)) {
			if (!test_run_unsupported("WILD")) {
				printf("POINTER_LIFETIME_FAIL: WILD did not execute errno=%d\n", errno);
				failures++;
			}
		} else {
			printf("wild_survived=%d wild_load_value=%lu retval=%u\n",
			       arena[3] == 0x5afe, arena[2], attr.test.retval);
			if (arena[3] != 0x5afe) {
				puts("POINTER_LIFETIME_FAIL: WILD sentinel not stored");
				failures++;
			}
		}
	}

	/* 2. the wake_up_var shape: rejected, and the reason is termination only */
	arena[1] = 0;
	n = build_walk(code, arena_fd, array_fd, 0, 0);
	load_case("WALK_ORDINARY", code, n, BPF_F_SLEEPABLE, 0);
	require_reject_reason("WALK_ORDINARY", "infinite loop detected");

	/* 3. The exact implementation mode accepts the unchanged real backedge. */
	n = build_walk(code, arena_fd, array_fd, 0, 0);
	fd = invariant_mode ? load_case("WALK_INVARIANT", code, n, impl_flags, 1) : -1;
	if (fd >= 0) {
		arena[1] = 0;
		memset(&attr, 0, sizeof(attr));
		attr.test.prog_fd = fd;
		if (bpf(BPF_PROG_TEST_RUN, &attr)) {
			if (!test_run_unsupported("WALK_INVARIANT")) {
				printf("POINTER_LIFETIME_FAIL: WALK_INVARIANT did not execute errno=%d\n", errno);
				failures++;
			}
		} else {
			/* the walk ends on the node whose next word is 0, so it
			 * runs NODES + 1 iterations; anything else means the
			 * loop was mis-encoded, not that the walk is bounded. */
			printf("walk_visited=%lu expected=%d retval=%u\n",
			       arena[1], NODES + 1, attr.test.retval);
			if (arena[1] != NODES + 1) {
				puts("POINTER_LIFETIME_FAIL: WALK_INVARIANT visited count");
				failures++;
			}
		}
	}

	/* 3b. the same walk with the frontier's in-body call and exit edge */
	arena[1] = 0;
	n = build_walk(code, arena_fd, array_fd, 0, 4);
	load_case("WALK_CALL_ORD", code, n, BPF_F_SLEEPABLE, 0);
	require_reject_reason("WALK_CALL_ORD", "infinite loop detected");
	n = build_walk(code, arena_fd, array_fd, 0, 4);
	fd = invariant_mode ? load_case("WALK_CALL_INV", code, n, impl_flags, 1) : -1;
	if (fd >= 0) {
		arena[1] = 0;
		memset(&attr, 0, sizeof(attr));
		attr.test.prog_fd = fd;
		if (bpf(BPF_PROG_TEST_RUN, &attr)) {
			if (!test_run_unsupported("WALK_CALL_INV")) {
				printf("POINTER_LIFETIME_FAIL: WALK_CALL_INV did not execute errno=%d\n", errno);
				failures++;
			}
		} else {
			printf("walk_call_visited=%lu expected=%d retval=%u\n",
			       arena[1], NODES + 1, attr.test.retval);
			if (arena[1] != NODES + 1) {
				puts("POINTER_LIFETIME_FAIL: WALK_CALL_INV visited count");
				failures++;
			}
		}
	}

	/* 4-6. accepting such a loop must not license these */
	n = build_walk(code, arena_fd, array_fd, 0, 1);
	load_case("STACK_GROW_INV", code, n, impl_flags, 0);
	require_reject_reason("STACK_GROW_INV", "invalid write to stack");
	n = build_walk(code, arena_fd, array_fd, 0, 2);
	load_case("MAPVAL_GROW_INV", code, n, impl_flags, 0);
	require_reject_reason("MAPVAL_GROW_INV", "invalid access to map value");
	n = build_walk(code, arena_fd, array_fd, 0, 3);
	load_case("MAPVAL_UNTRUST_INV", code, n, impl_flags, 0);
	require_reject_reason("MAPVAL_UNTRUST_INV", "unbounded min value");
	n = build_precision_second_iteration(code);
	load_case("PRECISION_SECOND", code, n, impl_flags, 0);
	if (invariant_mode)
		require_reject_reason("PRECISION_SECOND", "invalid write to stack");
	else
		require_reject_reason("PRECISION_SECOND", "infinite loop detected");

	/* 7-8. reference lifetime across the backedge, in both modes: state
	 * containment must not admit a leaked or already-released reference. */
	n = build_ref_leak(code, ringbuf_fd);
	load_case("REF_LEAK", code, n, BPF_F_SLEEPABLE, 0);
	require_reject_reason("REF_LEAK", "Unreleased reference");
	load_case("REF_LEAK_INV", code, n, impl_flags, 0);
	require_reject_reason("REF_LEAK_INV", "Unreleased reference");
	n = build_uaf_second_iteration(code, ringbuf_fd);
	load_case("UAF_SECOND_ITER", code, n, BPF_F_SLEEPABLE, 0);
	require_reject_reason("UAF_SECOND_ITER", "invalid mem access 'scalar'");
	load_case("UAF_SECOND_ITER_INV", code, n, impl_flags, 0);
	require_reject_reason("UAF_SECOND_ITER_INV", "invalid mem access 'scalar'");

	/* 8b. The two operations the packer removes from this loop are not
	 * expressible in verified BPF from this program type, in either mode,
	 * so nothing the loop invariant proves can cover them. */
	n = build_indirect_call(code, arena_fd);
	load_case("INDIRECT_CALL", code, n, BPF_F_SLEEPABLE, 0);
	if (invariant_mode)
		load_case("INDIRECT_CALL_INV", code, n, impl_flags, 0);
	n = build_spin_lock(code, array_fd);
	load_case("SPIN_LOCK", code, n, BPF_F_SLEEPABLE, 0);
	if (invariant_mode)
		load_case("SPIN_LOCK_INV", code, n, impl_flags, 0);

	/* 9. The new mode must not widen anyone's authority: the flag is admitted
	 * only on a sleepable syscall program with exactly those two flags. */
	if (invariant_mode) {
		n = build_walk(code, arena_fd, array_fd, 0, 0);
		load_case("AUTH_NO_SLEEPABLE", code, n, BPF_F_EBPFOS_INVARIANTS, 0);
		load_case("AUTH_EXTRA_FLAG", code, n,
			  IMPL_FLAGS | BPF_F_TEST_REG_INVARIANTS, 0);
		prog_type_override = BPF_PROG_TYPE_TRACEPOINT;
		load_case("AUTH_OTHER_TYPE", code, n, IMPL_FLAGS, 0);
		/* control: the same program and type without the flag, so a
		 * rejection above is attributable to the flag and not to the
		 * program type being unavailable in this kernel. */
		fd = load_case("AUTH_OTHER_TYPE_CTL", code, n, 0, 0);
		prog_type_override = 0;
		if (fd < 0)
			puts("AUTH_OTHER_TYPE inconclusive: this kernel rejects the "
			     "control program type as well, so only the flag-shape "
			     "gates (AUTH_NO_SLEEPABLE, AUTH_EXTRA_FLAG) are measured");
	}

	if (failures) {
		printf("POINTER_LIFETIME_PROBE_FAIL failures=%d\n", failures);
		return 1;
	}
	if (skipped_runs)
		printf("POINTER_LIFETIME_PROBE_VERIFICATION_ONLY skipped_runs=%d\n", skipped_runs);
	puts("POINTER_LIFETIME_PROBE_PASS");
	return 0;
}
