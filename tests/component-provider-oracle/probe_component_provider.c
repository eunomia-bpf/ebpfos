// SPDX-License-Identifier: MIT
/* The call-semantics oracle, applied to the real component provider ABI.
 *
 * `bpf_ebpfos_executor_root_call` runs a provider as
 * `bpf_prog_run(provider, context)` where `context` is a 304-byte
 * `struct ebpfos_component_call_frame`, and returns the provider's value as
 * `call->provider_status` (kernel/ebpfos/executor_root.c). The provider itself
 * must be a component-marked sleepable SYSCALL program
 * (`ebpfos_executor_provider_supported`). All of that is loadable and runnable
 * from userspace today, so the callee half of a true generated call can be
 * tested for real rather than with a test double.
 *
 * Measured here, and it shapes everything below: `bpf_prog_test_run` refuses a
 * component-marked program outright with -EPERM (kernel/bpf/syscall.c). A
 * component provider is therefore invocable ONLY through the executor, so its
 * execution cannot be shown by a TEST_RUN shortcut or stood in for by a test
 * double. This probe consequently reports two distinct halves: the component
 * providers are load-only by kernel policy, and an identical non-component twin
 * carries the execution-backed frame-contract claims.
 *
 * What this probe does NOT cover, and does not claim: publishing a binding
 * needs an admitted publisher meta program
 * (`ebpfos_admission_root_publisher_program`), so the executor's lookup, epoch
 * pin, import validation and discriminator check are not exercised here. Those
 * belong to the integration lane. The provider is invoked the same way the
 * executor invokes it, with the same frame, so the argument/return/effect
 * claims transfer; the binding claims do not.
 */
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})

/* struct ebpfos_component_call_frame, include/linux/ebpfos.h:146 */
#define F_VERSION     0
#define F_FLAGS       4
#define F_METHOD_ID   8
#define F_OBJECT_ID   16
#define F_EPOCH       24
#define F_INPUT_SIZE  32
#define F_OUTPUT_CAP  36
#define F_INPUT       40
#define F_STATUS      168	/* first writable byte */
#define F_OUTPUT_SIZE 172
#define F_OUTPUT      176
#define F_SIZE        304

#define METHOD_A   0x5117
#define METHOD_B   0x6228
#define OPERAND_1  0x23
#define OPERAND_2  0x07		/* Sol's KUnit slice adds 35 + 7 -> 42 */
#define WITNESS_A  0xA11CA11EEUL
#define WITNESS_B  0xB0BCA11EEUL

static char log_buffer[1 << 16];
static unsigned char frame[F_SIZE];
static int failures;
static int executed_groups;
static int load_only_groups;

static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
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

static int load_provider(const char *name, struct bpf_insn *code, int n,
			 unsigned int flags, int expect_ok)
{
	union bpf_attr attr = {0};
	int program;

	memset(log_buffer, 0, sizeof(log_buffer));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = flags;
	attr.insn_cnt = n;
	attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer;
	attr.log_size = sizeof(log_buffer);
	attr.log_level = 1;
	program = bpf(BPF_PROG_LOAD, &attr);
	printf("case=%-22s verified=%d errno=%d reason=\"%s\"\n", name, program >= 0,
	       program < 0 ? errno : 0, program >= 0 ? "" : last_log_lines());
	if (expect_ok >= 0 && (program >= 0) != !!expect_ok) {
		printf("PROVIDER_ORACLE_FAIL: %s expected %s\n", name,
		       expect_ok ? "VERIFIED" : "REJECTED");
		failures++;
	}
	return program;
}

static void frame_init(unsigned long method)
{
	memset(frame, 0, sizeof(frame));
	*(unsigned int *)(frame + F_VERSION) = 1;
	*(unsigned long *)(frame + F_METHOD_ID) = method;
	*(unsigned long *)(frame + F_OBJECT_ID) = 0x0B1EC7;
	*(unsigned int *)(frame + F_INPUT_SIZE) = 16;
	*(unsigned int *)(frame + F_OUTPUT_CAP) = 128;
	*(unsigned long *)(frame + F_INPUT) = OPERAND_1;
	*(unsigned long *)(frame + F_INPUT + 8) = OPERAND_2;
}

/* Runs the provider exactly as the executor does: the frame is the context.
 * Returns 1 if it ran, 0 if this kernel cannot execute programs. */
static int run_provider(const char *name, int fd, unsigned int *retval)
{
	union bpf_attr attr = {0};

	attr.test.prog_fd = fd;
	attr.test.ctx_in = (unsigned long)frame;
	attr.test.ctx_size_in = F_SIZE;
	if (!bpf(BPF_PROG_TEST_RUN, &attr)) {
		*retval = attr.test.retval;
		return 1;
	}
	if (errno == 1) {
		printf("%s: EXECUTION REFUSED BY POLICY (-EPERM): a component program "
		       "is invocable only through bpf_ebpfos_executor_root_call\n", name);
		load_only_groups++;
		return 0;
	}
	if (errno == 524 || errno == 95) {
		printf("%s: NOT EXECUTED (errno=%d); semantic claims not established\n",
		       name, errno);
		load_only_groups++;
		return 0;
	}
	printf("PROVIDER_ORACLE_FAIL: %s execution failed errno=%d\n", name, errno);
	failures++;
	return 0;
}

/* A real provider: reads its arguments out of the read-only half of the frame,
 * writes its results into the writable half, and returns a status derived from
 * the arguments. This is the callee contract a placeholder cannot meet. */
static int build_provider(struct bpf_insn *c, unsigned long witness, int method_bias)
{
	int n = 0;

	/* r2 = method_id, r3 = input[0], r4 = input[1] */
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 2, 1, F_METHOD_ID, 0);
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 3, 1, F_INPUT, 0);
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 4, 1, F_INPUT + 8, 0);
	/* output[0] = input[0] + input[1] */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 5, 3, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_X, 5, 4, 0, 0);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 5, F_OUTPUT, 0);
	/* output[1] = this provider's identity witness */
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 6, 0, 0, (unsigned int)witness);
	c[n++] = I(0,0,0,0, witness >> 32);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 6, F_OUTPUT + 8, 0);
	/* output[2] = the method it was asked for, echoed back */
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 1, 2, F_OUTPUT + 16, 0);
	/* output_size and status are part of the writable half too */
	c[n++] = I(BPF_ST|BPF_W|BPF_MEM, 1, 0, F_OUTPUT_SIZE, 24);
	c[n++] = I(BPF_ST|BPF_W|BPF_MEM, 1, 0, F_STATUS, 0);
	/* return (input[0] + input[1] + bias) : the executor's provider_status */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 0, 5, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 0, 0, 0, method_bias);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

/* The callee-side placeholder: a provider that does nothing at all. */
static int build_noop(struct bpf_insn *c)
{
	int n = 0;

	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

static int build_write_input(struct bpf_insn *c)
{
	int n = 0;

	c[n++] = I(BPF_ST|BPF_DW|BPF_MEM, 1, 0, F_INPUT, 0xdead);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

static int build_past_frame(struct bpf_insn *c)
{
	int n = 0;

	c[n++] = I(BPF_ST|BPF_DW|BPF_MEM, 1, 0, F_SIZE, 1);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

static int build_atomic_frame(struct bpf_insn *c)
{
	int n = 0;

	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 2, 0, 0, 1);
	c[n++] = I(BPF_STX|BPF_ATOMIC|BPF_DW, 1, 2, F_OUTPUT + 32, BPF_ADD|BPF_FETCH);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

static int build_map_using(struct bpf_insn *c, int map_fd)
{
	int n = 0;

	c[n++] = I(BPF_ST|BPF_W|BPF_MEM, 10, 0, -4, 0);
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1, BPF_PSEUDO_MAP_FD, 0, map_fd);
	c[n++] = I(0,0,0,0,0);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 2, 10, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 2, 0, 0, -4);
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_map_lookup_elem);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

/* The oracle over the real frame: what must hold after a real provider ran. */
static int oracle(const char *name, unsigned int retval, unsigned long method,
		  unsigned long witness, int bias)
{
	unsigned long want = OPERAND_1 + OPERAND_2;
	int bad = 0;

	if (*(unsigned long *)(frame + F_OUTPUT) != want) {
		printf("  %s memory effect absent: output[0]=%lx want %lx\n", name,
		       *(unsigned long *)(frame + F_OUTPUT), want);
		bad++;
	}
	if (*(unsigned long *)(frame + F_OUTPUT + 8) != witness) {
		printf("  %s identity witness absent: %lx want %lx\n", name,
		       *(unsigned long *)(frame + F_OUTPUT + 8), witness);
		bad++;
	}
	if (*(unsigned long *)(frame + F_OUTPUT + 16) != method) {
		printf("  %s arguments not propagated: echoed method=%lx want %lx\n",
		       name, *(unsigned long *)(frame + F_OUTPUT + 16), method);
		bad++;
	}
	if (retval != (unsigned int)(want + bias)) {
		printf("  %s return not derived from arguments: %x want %lx\n", name,
		       retval, want + bias);
		bad++;
	}
	if (*(unsigned long *)(frame + F_INPUT) != OPERAND_1 ||
	    *(unsigned long *)(frame + F_METHOD_ID) != method) {
		printf("  %s the caller's read-only half was modified\n", name);
		bad++;
	}
	printf("  %s frame oracle: %s (%d of 5 claims failed)\n", name,
	       bad ? "NOT SATISFIED" : "satisfied", bad);
	return bad;
}

int main(void)
{
	struct bpf_insn code[48];
	union bpf_attr attr;
	unsigned int retval = 0;
	int fd, twin_a, twin_b, twin_noop, map_fd, n, i;

	memset(&attr, 0, sizeof(attr));
	attr.map_type = BPF_MAP_TYPE_ARRAY;
	attr.key_size = 4;
	attr.value_size = 8;
	attr.max_entries = 1;
	map_fd = bpf(BPF_MAP_CREATE, &attr);
	printf("component_call_frame_size=%d map_fd=%d\n", F_SIZE, map_fd);

	/* ---- half 1: the real component ABI, load-only by kernel policy ---- */
	n = build_provider(code, WITNESS_A, 0);
	fd = load_provider("COMPONENT_PROVIDER", code, n,
			   BPF_F_EBPFOS_COMPONENT | BPF_F_SLEEPABLE, 1);
	if (fd >= 0) {
		frame_init(METHOD_A);
		if (run_provider("COMPONENT_PROVIDER", fd, &retval)) {
			executed_groups++;
			if (oracle("COMPONENT_PROVIDER", retval, METHOD_A, WITNESS_A, 0))
				failures++;
		}
	}

	/* what the component frame ABI refuses, measured rather than assumed */
	n = build_write_input(code);
	load_provider("WRITES_READONLY_HALF", code, n,
		      BPF_F_EBPFOS_COMPONENT | BPF_F_SLEEPABLE, 0);
	n = build_past_frame(code);
	load_provider("PAST_FRAME_END", code, n,
		      BPF_F_EBPFOS_COMPONENT | BPF_F_SLEEPABLE, 0);
	n = build_atomic_frame(code);
	load_provider("ATOMIC_ON_FRAME", code, n,
		      BPF_F_EBPFOS_COMPONENT | BPF_F_SLEEPABLE, 0);
	n = build_map_using(code, map_fd);
	load_provider("PROVIDER_USES_MAP", code, n,
		      BPF_F_EBPFOS_COMPONENT | BPF_F_SLEEPABLE, 0);

	/* ---- half 2: an identical non-component twin, execution-backed ----
	 * The twin runs the same instructions over the same 304-byte frame and
	 * can be executed, so the argument/return/effect claims are established
	 * here. It is NOT a provider: the executor would refuse it
	 * (ebpfos_executor_provider_supported requires the component mark). */
	n = build_provider(code, WITNESS_A, 0);
	twin_a = load_provider("TWIN_A", code, n, BPF_F_SLEEPABLE, 1);
	if (twin_a >= 0) {
		frame_init(METHOD_A);
		if (run_provider("TWIN_A", twin_a, &retval)) {
			executed_groups++;
			printf("TWIN_A: executed retval=%u (the executor's provider_status)\n",
			       retval);
			if (oracle("TWIN_A", retval, METHOD_A, WITNESS_A, 0)) {
				puts("PROVIDER_ORACLE_FAIL: a real callee missed the contract");
				failures++;
			}
			for (i = 0; i < 2; i++) {
				frame_init(METHOD_A);
				run_provider("TWIN_A", twin_a, &retval);
				if (oracle("TWIN_A_REPEAT", retval, METHOD_A, WITNESS_A, 0))
					failures++;
			}
		}
	}

	n = build_noop(code);
	twin_noop = load_provider("TWIN_NOOP", code, n, BPF_F_SLEEPABLE, 1);
	if (twin_noop >= 0) {
		frame_init(METHOD_A);
		if (run_provider("TWIN_NOOP", twin_noop, &retval)) {
			executed_groups++;
			if (!oracle("TWIN_NOOP", retval, METHOD_A, WITNESS_A, 0)) {
				puts("PROVIDER_ORACLE_FAIL: a no-op callee satisfied the contract");
				failures++;
			} else {
				puts("  TWIN_NOOP correctly fails the frame contract");
			}
		}
	}

	n = build_provider(code, WITNESS_B, 1);
	twin_b = load_provider("TWIN_B", code, n, BPF_F_SLEEPABLE, 1);
	if (twin_b >= 0) {
		frame_init(METHOD_A);
		if (run_provider("TWIN_B_AS_A", twin_b, &retval)) {
			executed_groups++;
			if (!oracle("TWIN_B_AS_A", retval, METHOD_A, WITNESS_A, 0)) {
				puts("PROVIDER_ORACLE_FAIL: the wrong callee passed A's contract");
				failures++;
			} else {
				puts("  TWIN_B_AS_A correctly fails A's contract");
			}
		}
		frame_init(METHOD_B);
		if (run_provider("TWIN_B", twin_b, &retval))
			if (oracle("TWIN_B", retval, METHOD_B, WITNESS_B, 1))
				failures++;
	}

	printf("executed_claim_groups=%d load_only_claim_groups=%d\n",
	       executed_groups, load_only_groups);
	if (failures) {
		printf("PROVIDER_ORACLE_FAIL failures=%d\n", failures);
		return 1;
	}
	if (!executed_groups) {
		puts("PROVIDER_ORACLE_LOAD_ONLY: verified only, semantics NOT established");
		return 1;
	}
	puts("PROVIDER_ORACLE_PASS: frame contract execution-backed on the twin; "
	     "the component provider itself is load-only by kernel policy");
	return 0;
}
