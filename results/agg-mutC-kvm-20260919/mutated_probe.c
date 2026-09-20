// SPDX-License-Identifier: MIT
/* Does a 16-byte aggregate holding two pointer words survive a source->stack
 * copy and a typed callee, with both pointer identities intact?
 *
 * This is the shape the real frontier dies on. At packed instruction 103153 the
 * compiler reloads an aggregate's second word from the caller frame:
 *
 *   103153: (79) r1 = *(u64 *)(r2 +8)     ; reload the aggregate's 2nd word
 *   103154: (79) r1 = *(u64 *)(r1 +48)    ; deref its pointee
 *   103156: (79) r1 = *(u64 *)(r1 +24)    ; R1 invalid mem access 'scalar'
 *
 * The word is copied to the stack and reloaded, and what comes back is a bare
 * scalar, so the dereference is refused. The question this probe answers with
 * real JIT execution is what the *upstream* verifier requires for that shape:
 * a reloaded pointer word is dereferenceable only after it is re-typed with
 * addr_space_cast.
 *
 * Four one-shot programs (no loops), each with one typed subprogram:
 *
 *   P_null     first word 0, second word an arena node. The callee branches on
 *              the first word so the verifier explores BOTH paths, and
 *              dereferences the second word through the cast. Expect VERIFIED,
 *              JIT'd, and the node's value returned.
 *   P_nonnull  the same verified program run with a real first word: both
 *              identities must dereference. Same fd, different memory, so the
 *              data difference is the only variable.
 *   N_no_cast  the aggregate copy is identical but the callee dereferences the
 *              reloaded second word WITHOUT re-typing it. Must be REJECTED with
 *              `invalid mem access 'scalar'` -- this is what makes the cast
 *              load-bearing rather than decorative.
 *   N_retag    an arbitrary scalar (a helper result), not a word copied from
 *              the aggregate, is stored to the stack and re-typed. Recorded,
 *              not asserted: the pinned verifier is permissive on
 *              addr_space_cast, so this measures what upstream does rather than
 *              asserting a toolchain contract it may not hold.
 */
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
static char log_buffer[65536];
static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

#define BASE (1UL << 44)
#define NODE_VALUE 0x41U          /* value in each pointer word's pointee */
#define AGG_FIRST  (BASE + 32)    /* a real node, for the non-null first word */
#define AGG_SECOND (BASE + 64)    /* the aggregate's arena second word */

static int load_prog(const struct bpf_insn *code, int n, int *out_jited)
{
	union bpf_attr attr = {0};
	struct bpf_prog_info info = {0};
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
	if (fd < 0) {
		printf("load errno=%d\n%s\n", errno, log_buffer);
		return fd;
	}
	if (out_jited) {
		memset(&attr, 0, sizeof(attr));
		attr.info.bpf_fd = fd;
		attr.info.info_len = sizeof(info);
		attr.info.info = (unsigned long)&info;
		if (bpf(BPF_OBJ_GET_INFO_BY_FD, &attr))
			return -1;
		*out_jited = info.jited_prog_len;
	}
	return fd;
}

/* cast_second: re-type the reloaded second word before dereferencing it.
 * retag_helper: place a helper result (an arbitrary scalar) in the second
 *   word's slot instead of a word copied out of the aggregate. */
static int build(struct bpf_insn *code, int map, int cast_second, int retag_helper)
{
	int n = 0, jeq, second;

	/* ---- main ---- */
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, map);
	code[n++] = I(0, 0, 0, 0, 0);
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, 0, 0, (unsigned)BASE);
	code[n++] = I(0, 0, 0, 0, (unsigned)(BASE >> 32));
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 1, BPF_ADDR_SPACE_CAST, 1);

	if (retag_helper) {
		/* Nothing is copied from the aggregate. Word 0 is a defined zero
		 * so the callee's load of it is legal, and word 1 holds an
		 * arbitrary helper result -- the "retag a scalar" case. */
		code[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 10, 1, -16, 0);
		code[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ktime_get_ns);
		code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 2, 0, 0, 0);
		code[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 10, 2, -8, 0);
	} else {
		/* Copy the 16-byte aggregate from the arena to the caller frame:
		 * word 0 -> fp-16, word 1 -> fp-8. This is the frontier's copy. */
		code[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 2, 1, 0, 0);
		code[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 10, 2, -16, 0);
		code[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 2, 1, 8, 0);
		code[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 10, 2, -8, 0);
	}

	/* r1 = &aggregate-on-caller-frame, passed to the typed callee. */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 10, 0, 0);
	code[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 1, 0, 0, -16);
	code[n++] = I(BPF_JMP|BPF_CALL, 0, BPF_PSEUDO_CALL, 0, 1);
	code[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);

	/* ---- callee: r1 -> the 16-byte aggregate ---- */
	code[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 2, 1, 0, 0);   /* first word */
	code[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 3, 1, 8, 0);   /* second word */
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);

	/* Null-safe first word: one forward branch, no back edge, so both the
	 * null and non-null successors are verified. */
	jeq = n;
	code[n++] = I(BPF_JMP|BPF_JEQ|BPF_K, 2, 0, 0, 0);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 2, 2, BPF_ADDR_SPACE_CAST, 1);
	code[n++] = I(BPF_LDX|BPF_W|BPF_MEM, 4, 2, 0, 0);    /* deref 1st word */
	code[n++] = I(BPF_ALU64|BPF_ADD|BPF_X, 0, 4, 0, 0);

	second = n;
	code[jeq].off = second - (jeq + 1);

	/* Second word: the frontier's deref, with or without re-typing. */
	if (cast_second)
		code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 3, 3, BPF_ADDR_SPACE_CAST, 1);
	code[n++] = I(BPF_LDX|BPF_W|BPF_MEM, 5, 3, 0, 0);    /* deref 2nd word */
	code[n++] = I(BPF_ALU64|BPF_ADD|BPF_X, 0, 5, 0, 0);
	code[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

int main(void)
{
	static struct bpf_insn code[64];
	union bpf_attr attr = {0};
	unsigned long *mem;
	int map, fd, jited = 0, n;

	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = 1;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = BASE;
	map = bpf(BPF_MAP_CREATE, &attr);
	if (map < 0) { printf("map errno=%d\n", errno); return 1; }
	mem = mmap((void *)BASE, 4096, PROT_READ | PROT_WRITE,
		   MAP_SHARED | MAP_FIXED, map, 0);
	if (mem == MAP_FAILED) { printf("mmap errno=%d\n", errno); return 1; }

	/* Aggregate at BASE+0: word0 = first, word1 = second (both pointer
	 * words). Each pointee holds NODE_VALUE. */
	mem[0] = 0;                        /* first word: null case initially */
	mem[1] = AGG_SECOND;
	mem[(AGG_FIRST - BASE) / 8] = NODE_VALUE;
	mem[(AGG_SECOND - BASE) / 8] = NODE_VALUE;

	/* P_null: first word 0, second word a real arena node. */
	n = build(code, map, 1, 0);
	fd = load_prog(code, n, &jited);
	if (fd < 0) { puts("AGG_PTR_IDENTITY_FAIL: P_null rejected"); return 1; }
	if (!jited) { puts("AGG_PTR_IDENTITY_FAIL: P_null has no JIT bytes"); return 1; }
	memset(&attr, 0, sizeof(attr));
	attr.test.prog_fd = fd;
	if (bpf(BPF_PROG_TEST_RUN, &attr)) { puts("AGG_PTR_IDENTITY_FAIL: P_null run"); return 1; }
	printf("P_null jited=%d retval=%u expected=%u\n",
	       jited, attr.test.retval, NODE_VALUE);
	if (attr.test.retval != NODE_VALUE) {
		puts("AGG_PTR_IDENTITY_FAIL: P_null second-word deref wrong");
		return 1;
	}

	/* P_nonnull: same verified program, first word now a real node. Both
	 * pointer identities must dereference. */
	mem[0] = AGG_FIRST;
	memset(&attr, 0, sizeof(attr));
	attr.test.prog_fd = fd;
	if (bpf(BPF_PROG_TEST_RUN, &attr)) { puts("AGG_PTR_IDENTITY_FAIL: P_nonnull run"); return 1; }
	printf("P_nonnull retval=%u expected=%u\n", attr.test.retval, 2 * NODE_VALUE);
	if (attr.test.retval != 2 * NODE_VALUE) {
		puts("AGG_PTR_IDENTITY_FAIL: P_nonnull lost a pointer identity");
		return 1;
	}
	close(fd);

	/* N_no_cast: the reloaded second word dereferenced without re-typing. */
	n = build(code, map, 1, 0);  /* MUTATION: negative now casts */
	fd = load_prog(code, n, &jited);
	if (fd >= 0) {
		puts("AGG_PTR_IDENTITY_FAIL: N_no_cast unexpectedly verified");
		return 1;
	}
	if (!strstr(log_buffer, "invalid mem access 'scalar'")) {
		puts("AGG_PTR_IDENTITY_FAIL: N_no_cast rejected for the wrong reason");
		return 1;
	}
	puts("N_no_cast rejected: invalid mem access 'scalar'");

	/* N_retag: an arbitrary scalar routed through the cast. Recorded, not
	 * asserted -- see the header. */
	n = build(code, map, 1, 1);
	fd = load_prog(code, n, &jited);
	if (fd < 0)
		printf("N_retag rejected errno=%d (upstream refuses a non-copy scalar)\n",
		       errno);
	else
		puts("N_retag accepted (pinned verifier is permissive on addr_space_cast)");

	puts("AGGREGATE_POINTER_IDENTITY_EXECUTION_PASS");
	return 0;
}
