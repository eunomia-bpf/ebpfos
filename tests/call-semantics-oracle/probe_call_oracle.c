// SPDX-License-Identifier: MIT
/* An executable oracle for real callee semantics.
 *
 * The packer replaces most canonical call sites with `call bpf_ktime_get_ns`
 * (6,149 of 7,112 in tujr-bounded-memory-v6-auth7). A load that verifies such a
 * program proves nothing about the callee, so acceptance needs a check that a
 * no-op substitution cannot pass. This fixture is that check, written against
 * the effects a real callee has rather than against any metadata:
 *
 *   argument propagation   the callee writes r2..r5 where the caller can read them
 *   return propagation     the caller's observed r0 is a function of those args
 *   visible mutation       state the callee wrote is there after the call returns
 *   effect multiplicity    three calls leave three increments, not one
 *   target discrimination  which admitted target ran is observable, and an
 *                          out-of-set selector reaches the fallback, not a callee
 *   callee-created lifetime a reference acquired inside the callee and released
 *                          by the caller (load-time claim, reported separately)
 *
 * Every claim is asserted over arena words after BPF_PROG_TEST_RUN, so a
 * placeholder call fails it. The PLACEHOLDER case is the regression: the same
 * program with the call rewritten exactly as the packer rewrites it must load
 * and must FAIL this oracle.
 *
 * Verification and execution are reported separately. Where BPF_PROG_TEST_RUN
 * is unavailable (no CONFIG_NET) the semantic claims are NOT established, and
 * the probe says so instead of passing.
 */
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
#define ARENA_BASE (1UL << 44)

/* arena word slots, in u64 units */
#define S_SELECTOR  0
#define S_WITNESS_A 1
#define S_WITNESS_B 2
#define S_ARG2      3
#define S_ARG3      4
#define S_ARG4      5
#define S_ARG5      6
#define S_RETURN    7
#define S_COUNTER   8
#define S_FALLBACK  9
#define S_REFERENCE 10
#define S_LOCKWORD  11
#define S_PREVIOUS  12
#define S_WORDS     14

#define ARG2 0x11
#define ARG3 0x22
#define ARG4 0x33
#define ARG5 0x44
#define WITNESS_A 0xA110CEA11
#define WITNESS_B 0xB0BB1EB0B
#define WITNESS_F 0xFA11BACC
#define WITNESS_R 0x5EFE5EFE

static char log_buffer[1 << 16];
static int failures;
static int executed_claims;
static int load_only_claims;

static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int emit_arena_base(struct bpf_insn *c, int n, int arena_fd, int reg)
{
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, reg, BPF_PSEUDO_MAP_FD, 0, arena_fd);
	c[n++] = I(0,0,0,0,0);
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, reg, 0, 0, (unsigned int)ARENA_BASE);
	c[n++] = I(0,0,0,0, ARENA_BASE >> 32);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, reg, reg, BPF_ADDR_SPACE_CAST, 1);
	return n;
}

/* A callee with observable semantics: it records the arguments it was actually
 * given, stamps its own identity, counts its invocations, and returns a value
 * derived from the arguments. r1 is the arena base. */
static int emit_callee(struct bpf_insn *c, int n, unsigned long witness, int count)
{
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 2, S_ARG2 * 8, 0);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 3, S_ARG3 * 8, 0);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 4, S_ARG4 * 8, 0);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 5, S_ARG5 * 8, 0);
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 0, 0, 0, (unsigned int)witness);
	c[n++] = I(0,0,0,0, witness >> 32);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 0,
		   (witness == WITNESS_A ? S_WITNESS_A : S_WITNESS_B) * 8, 0);
	if (count) {
		c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 0, 1, S_COUNTER * 8, 0);
		c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 0, 0, 0, 1);
		c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 0, S_COUNTER * 8, 0);
		/* a synchronising effect only the real callee can have: an atomic
		 * read-modify-write, whose fetched previous value the caller also
		 * sees. A placeholder leaves both words at zero. */
		c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 1);
		c[n++] = I(BPF_STX|BPF_ATOMIC|BPF_DW, 1, 0, S_LOCKWORD * 8,
			   BPF_ADD | BPF_FETCH);
		c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 0, S_PREVIOUS * 8, 0);
	}
	/* return r2 + r3 + r4 + r5 */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 0, 2, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_X, 0, 3, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_X, 0, 4, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_X, 0, 5, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

static int emit_args(struct bpf_insn *c, int n)
{
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 6, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 2, 0, 0, ARG2);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 3, 0, 0, ARG3);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 4, 0, 0, ARG4);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 5, 0, 0, ARG5);
	return n;
}

/* case REAL_CALL: three real calls to the callee, all effects asserted. */
static int build_real_call(struct bpf_insn *c, int arena_fd)
{
	int n = 0, i, call_sites[3], callee;

	n = emit_arena_base(c, n, arena_fd, 6);
	for (i = 0; i < 3; i++) {
		n = emit_args(c, n);
		call_sites[i] = n;
		c[n++] = I(BPF_JMP|BPF_CALL, 0, BPF_PSEUDO_CALL, 0, 0);
	}
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 6, 0, S_RETURN * 8, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	callee = n;
	n = emit_callee(c, n, WITNESS_A, 1);
	for (i = 0; i < 3; i++)
		c[call_sites[i]].imm = callee - (call_sites[i] + 1);
	return n;
}

/* case PLACEHOLDER: the packer's exact substitution -- the call site becomes
 * `call bpf_ktime_get_ns` and the callee is gone. It must load, and it must not
 * satisfy the oracle. */
static int build_placeholder_call(struct bpf_insn *c, int arena_fd)
{
	int n = 0, i;

	n = emit_arena_base(c, n, arena_fd, 6);
	for (i = 0; i < 3; i++) {
		n = emit_args(c, n);
		c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ktime_get_ns);
	}
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 6, 0, S_RETURN * 8, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

/* case DISPATCH: a bounds-checked selector loaded from the arena chooses one of
 * two admitted targets; anything outside the set reaches the fallback and calls
 * nothing. This is the shape an erased indirect call has to take, because a
 * callx through a loaded register is not an opcode the kernel accepts. */
static int build_dispatch(struct bpf_insn *c, int arena_fd)
{
	int n = 0, out_of_set, not_a, call_a, call_b, done_a, callee_a, callee_b;

	n = emit_arena_base(c, n, arena_fd, 6);
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 7, 6, S_SELECTOR * 8, 0);
	out_of_set = n;
	c[n++] = I(BPF_JMP|BPF_JGT|BPF_K, 7, 0, 0, 1);	/* selector > 1 -> fallback */
	not_a = n;
	c[n++] = I(BPF_JMP|BPF_JNE|BPF_K, 7, 0, 0, 0);	/* selector != 0 -> target B */
	n = emit_args(c, n);
	call_a = n;
	c[n++] = I(BPF_JMP|BPF_CALL, 0, BPF_PSEUDO_CALL, 0, 0);
	done_a = n;
	c[n++] = I(BPF_JMP|BPF_JA, 0, 0, 0, 0);
	c[not_a].off = n - (not_a + 1);
	n = emit_args(c, n);
	call_b = n;
	c[n++] = I(BPF_JMP|BPF_CALL, 0, BPF_PSEUDO_CALL, 0, 0);
	c[done_a].off = n - (done_a + 1);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 6, 0, S_RETURN * 8, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	/* fallback: no call at all, just its own witness */
	c[out_of_set].off = n - (out_of_set + 1);
	c[n] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, WITNESS_F);
	c[n + 1] = I(0,0,0,0,0);
	n += 2;
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 6, 1, S_FALLBACK * 8, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	callee_a = n;
	n = emit_callee(c, n, WITNESS_A, 0);
	callee_b = n;
	n = emit_callee(c, n, WITNESS_B, 0);
	c[call_a].imm = callee_a - (call_a + 1);
	c[call_b].imm = callee_b - (call_b + 1);
	return n;
}

/* case CALLEE_REFERENCE: the callee acquires a reference and returns it; the
 * caller is the one that must release it. This asks whether the ABI propagates
 * a callee-created lifetime obligation across a real call at all. The
 * placeholder form of the same program returns a scalar and must be rejected. */
static int build_callee_reference(struct bpf_insn *c, int ringbuf_fd, int arena_fd,
				  int placeholder)
{
	int n = 0, jz, callee;

	n = emit_arena_base(c, n, arena_fd, 6);
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, ringbuf_fd);
	c[n++] = I(0,0,0,0,0);
	if (placeholder) {
		c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ktime_get_ns);
	} else {
		c[n] = I(BPF_JMP|BPF_CALL, 0, BPF_PSEUDO_CALL, 0, 0);
		n++;
	}
	jz = n;
	c[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 7, 0, 0, 0);
	c[n++] = I(BPF_ST|BPF_DW|BPF_MEM, 7, 0, 0, 1);		/* use the record */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 7, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 2, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ringbuf_submit);
	c[n] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, WITNESS_R);
	c[n + 1] = I(0,0,0,0,0);
	n += 2;
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 6, 1, S_REFERENCE * 8, 0);
	c[jz].off = n - (jz + 1);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	if (placeholder)
		return n;
	callee = n;
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 2, 0, 0, 8);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 3, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ringbuf_reserve);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	c[5 + 2].imm = callee - (5 + 2 + 1);	/* the pseudo-call emitted above */
	return n;
}

static const char *last_log_lines(void)
{
	static char line[300];
	int end = strlen(log_buffer), start, i, lines = 0;

	while (end > 0 && log_buffer[end - 1] == '\n')
		end--;
	start = end;
	while (start > 0 && lines < 2) {
		if (log_buffer[start - 1] == '\n' && ++lines == 2)
			break;
		start--;
	}
	for (i = 0; start + i < end && i < 290; i++)
		line[i] = log_buffer[start + i] == '\n' ? '|' : log_buffer[start + i];
	line[i] = 0;
	return line;
}

static int load_case(const char *name, struct bpf_insn *code, int n, int expect_ok)
{
	union bpf_attr attr = {0};
	int program;

	memset(log_buffer, 0, sizeof(log_buffer));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insn_cnt = n;
	attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer;
	attr.log_size = sizeof(log_buffer);
	attr.log_level = 1;
	program = bpf(BPF_PROG_LOAD, &attr);
	printf("case=%-18s verified=%d errno=%d reason=\"%s\"\n", name, program >= 0,
	       program < 0 ? errno : 0, program >= 0 ? "" : last_log_lines());
	if ((program >= 0) != !!expect_ok) {
		printf("CALL_ORACLE_FAIL: %s expected %s\n", name,
		       expect_ok ? "VERIFIED" : "REJECTED");
		failures++;
	}
	return program;
}

/* Returns 1 if the program ran, 0 if execution is unavailable on this kernel. */
static int run_case(const char *name, int fd)
{
	union bpf_attr attr = {0};

	attr.test.prog_fd = fd;
	if (!bpf(BPF_PROG_TEST_RUN, &attr)) {
		printf("%s: executed retval=%u\n", name, attr.test.retval);
		return 1;
	}
	if (errno == 524) {
		printf("%s: NOT EXECUTED (BPF_PROG_TEST_RUN needs CONFIG_NET); "
		       "semantic claims not established\n", name);
		load_only_claims++;
		return 0;
	}
	printf("CALL_ORACLE_FAIL: %s execution failed errno=%d\n", name, errno);
	failures++;
	return 0;
}

/* The oracle proper: what must be true of the arena after a real callee ran. */
static int oracle(const char *name, unsigned long *a, int calls, unsigned long witness)
{
	int bad = 0;

	if (a[S_ARG2] != ARG2 || a[S_ARG3] != ARG3 ||
	    a[S_ARG4] != ARG4 || a[S_ARG5] != ARG5) {
		printf("  %s arguments NOT propagated: %lx %lx %lx %lx\n", name,
		       a[S_ARG2], a[S_ARG3], a[S_ARG4], a[S_ARG5]);
		bad++;
	}
	if (a[S_RETURN] != ARG2 + ARG3 + ARG4 + ARG5) {
		printf("  %s return NOT derived from arguments: %lx (want %x)\n",
		       name, a[S_RETURN], ARG2 + ARG3 + ARG4 + ARG5);
		bad++;
	}
	if (a[witness == WITNESS_A ? S_WITNESS_A : S_WITNESS_B] != witness) {
		printf("  %s callee mutation NOT visible\n", name);
		bad++;
	}
	if (calls && a[S_COUNTER] != (unsigned long)calls) {
		printf("  %s effect multiplicity wrong: %lu calls recorded, want %d\n",
		       name, a[S_COUNTER], calls);
		bad++;
	}
	if (calls && (a[S_LOCKWORD] != (unsigned long)calls ||
		      a[S_PREVIOUS] != (unsigned long)calls - 1)) {
		printf("  %s atomic effect NOT visible: word=%lu fetched=%lu "
		       "(want %d and %d)\n", name, a[S_LOCKWORD], a[S_PREVIOUS],
		       calls, calls - 1);
		bad++;
	}
	printf("  %s oracle: %s (%d of %d claims failed)\n", name,
	       bad ? "NOT SATISFIED" : "satisfied", bad, calls ? 5 : 3);
	return bad;
}

static unsigned long *setup_arena(int *out_fd)
{
	union bpf_attr attr = {0};
	unsigned long *memory;
	int map;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map = bpf(BPF_MAP_CREATE, &attr);
	if (map < 0) { printf("arena create failed errno=%d\n", errno); return 0; }
	memory = mmap((void *)ARENA_BASE, 4096, PROT_READ | PROT_WRITE,
		      MAP_SHARED | MAP_FIXED, map, 0);
	if (memory == MAP_FAILED) { printf("arena mmap failed errno=%d\n", errno); return 0; }
	*out_fd = map;
	return memory;
}

static void clear(unsigned long *a)
{
	int i;

	for (i = 0; i < S_WORDS; i++)
		a[i] = 0;
}

int main(void)
{
	struct bpf_insn code[128];
	union bpf_attr attr;
	unsigned long *arena;
	int arena_fd = -1, ringbuf_fd, fd, n, ran;

	arena = setup_arena(&arena_fd);
	if (!arena) return 1;
	memset(&attr, 0, sizeof(attr));
	attr.map_type = BPF_MAP_TYPE_RINGBUF;
	attr.max_entries = 4096;
	ringbuf_fd = bpf(BPF_MAP_CREATE, &attr);
	printf("arena_fd=%d ringbuf_fd=%d\n", arena_fd, ringbuf_fd);

	/* 1. a real call satisfies every claim */
	clear(arena);
	n = build_real_call(code, arena_fd);
	fd = load_case("REAL_CALL", code, n, 1);
	if (fd >= 0) {
		ran = run_case("REAL_CALL", fd);
		if (ran) {
			executed_claims++;
			if (oracle("REAL_CALL", arena, 3, WITNESS_A)) {
				puts("CALL_ORACLE_FAIL: a real callee did not satisfy the oracle");
				failures++;
			}
		}
	}

	/* 2. the regression: the packer's substitution must NOT satisfy it */
	clear(arena);
	n = build_placeholder_call(code, arena_fd);
	fd = load_case("PLACEHOLDER", code, n, 1);
	if (fd >= 0) {
		ran = run_case("PLACEHOLDER", fd);
		if (ran) {
			executed_claims++;
			if (!oracle("PLACEHOLDER", arena, 3, WITNESS_A)) {
				puts("CALL_ORACLE_FAIL: a ktime placeholder satisfied the oracle");
				failures++;
			} else {
				puts("  PLACEHOLDER correctly fails the oracle");
			}
		}
	}

	/* 3. which admitted target ran is observable, and an out-of-set selector
	 * reaches the fallback instead of a callee */
	clear(arena);
	arena[S_SELECTOR] = 0;
	n = build_dispatch(code, arena_fd);
	fd = load_case("DISPATCH", code, n, 1);
	if (fd >= 0) {
		ran = run_case("DISPATCH_TARGET_A", fd);
		if (ran) {
			executed_claims++;
			if (oracle("DISPATCH_TARGET_A", arena, 0, WITNESS_A)) failures++;
			if (arena[S_WITNESS_B]) {
				puts("CALL_ORACLE_FAIL: target B ran when A was selected");
				failures++;
			}
			clear(arena);
			arena[S_SELECTOR] = 1;
			run_case("DISPATCH_TARGET_B", fd);
			if (oracle("DISPATCH_TARGET_B", arena, 0, WITNESS_B)) failures++;
			if (arena[S_WITNESS_A]) {
				puts("CALL_ORACLE_FAIL: target A ran when B was selected");
				failures++;
			}
			/* the wrong admitted target is detected as such: run B
			 * while asserting A's contract, and require the oracle
			 * to report the mismatch rather than pass it. */
			clear(arena);
			arena[S_SELECTOR] = 1;
			run_case("DISPATCH_WRONG_TARGET", fd);
			if (!oracle("DISPATCH_WRONG_TARGET", arena, 0, WITNESS_A)) {
				puts("CALL_ORACLE_FAIL: the wrong target satisfied A's contract");
				failures++;
			} else {
				puts("  DISPATCH_WRONG_TARGET correctly fails A's contract");
			}
			clear(arena);
			arena[S_SELECTOR] = 7;
			run_case("DISPATCH_OUT_OF_SET", fd);
			if (arena[S_WITNESS_A] || arena[S_WITNESS_B]) {
				puts("CALL_ORACLE_FAIL: an out-of-set selector reached a callee");
				failures++;
			} else if (arena[S_FALLBACK] != WITNESS_F) {
				puts("CALL_ORACLE_FAIL: out-of-set selector reached neither");
				failures++;
			} else {
				puts("  DISPATCH_OUT_OF_SET: fallback taken, no callee ran");
			}
		}
	}

	/* 4. a lifetime obligation created inside the callee. This half is a
	 * load-time claim about the ABI; its execution is reported separately. */
	clear(arena);
	n = build_callee_reference(code, ringbuf_fd, arena_fd, 0);
	fd = load_case("CALLEE_REFERENCE", code, n, 1);
	if (fd >= 0 && run_case("CALLEE_REFERENCE", fd)) {
		executed_claims++;
		printf("  callee-created reference released by caller: witness=%lx\n",
		       arena[S_REFERENCE]);
		if (arena[S_REFERENCE] != WITNESS_R) {
			puts("CALL_ORACLE_FAIL: the callee's reference path did not run");
			failures++;
		}
	}
	n = build_callee_reference(code, ringbuf_fd, arena_fd, 1);
	load_case("REFERENCE_PLACEHOLDER", code, n, 0);

	printf("executed_claim_groups=%d load_only_claim_groups=%d\n",
	       executed_claims, load_only_claims);
	if (failures) {
		printf("CALL_ORACLE_FAIL failures=%d\n", failures);
		return 1;
	}
	if (load_only_claims) {
		puts("CALL_ORACLE_LOAD_ONLY: programs verified, semantics NOT established");
		return 1;
	}
	puts("CALL_ORACLE_PASS: execution-backed");
	return 0;
}
