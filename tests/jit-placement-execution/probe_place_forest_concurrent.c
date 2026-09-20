// SPDX-License-Identifier: MIT
/* The same question as probe_place_concurrent.c, at the size the canonical
 * program has: while other CPUs are inside a forest of subprograms, place the
 * whole forest, over and over.
 *
 * Each placement registers a symbol per function and removes it again, so a
 * thousand-function program churns kallsyms and the JIT allocator hard while
 * concurrent callers are faulting on arena loads and resolving fixups through
 * exactly those symbols.
 */
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
#define ARENA_BASE (1UL << 44)
#define ARENA_PAGES 16
#define CONTEXT_BYTES 64
#define SUBPROGRAMS 1344
#define RUNNERS 3
#define PLACEMENTS 20
#define MAX_INSNS (SUBPROGRAMS * 8 + 64)

static char log_buffer[1 << 16];

static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

/* main: r6 = arena, value = 0, then call every subprogram in turn passing the
 * running value and the arena pointer. Each subprogram loads through the arena
 * -- which faults, because this arena has no pages -- and returns value + 1.
 */
static int build_forest(struct bpf_insn *code, int map_fd)
{
	int n = 0, index, main_end;

	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 6, BPF_PSEUDO_MAP_FD, 0, map_fd);
	code[n++] = I(0,0,0,0,0);
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 6, 0, 0, (unsigned int)ARENA_BASE);
	code[n++] = I(0,0,0,0, ARENA_BASE >> 32);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 6, BPF_ADDR_SPACE_CAST, 1);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0);
	for (index = 0; index < SUBPROGRAMS; index++) {
		code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 0, 0, 0);
		code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 2, 6, 0, 0);
		code[n++] = I(BPF_JMP|BPF_CALL, 0, BPF_PSEUDO_CALL, 0, 0);
	}
	code[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	main_end = n;
	for (index = 0; index < SUBPROGRAMS; index++) {
		int entry = n;

		code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 0, 1, 0, 0);
		code[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 3, 2, 0, 0);
		code[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 0, 0, 0, 1);
		code[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
		/* aim this subprogram's call site at where it actually landed */
		code[6 + index * 3 + 2].imm = entry - (6 + index * 3 + 2) - 1;
		(void)main_end;
	}
	return n;
}

int main(void)
{
	union bpf_attr attr;
	struct bpf_insn *code;
	unsigned char context[CONTEXT_BYTES];
	unsigned long *arena;
	int control, map_fd, forest, runner, placement, failures = 0;
	int children[RUNNERS];
	unsigned int count;

	code = mmap(NULL, MAX_INSNS * sizeof(*code), PROT_READ | PROT_WRITE,
		    MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (code == MAP_FAILED) { printf("code map errno=%d\n", errno); return 1; }
	memset(&attr, 0, sizeof(attr));
	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = ARENA_PAGES;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map_fd = bpf(BPF_MAP_CREATE, &attr);
	if (map_fd < 0) { printf("arena create errno=%d\n", errno); return 1; }
	arena = mmap((void *)ARENA_BASE, ARENA_PAGES * 4096,
		     PROT_READ | PROT_WRITE, MAP_SHARED | MAP_FIXED, map_fd, 0);
	if (arena == MAP_FAILED) { printf("arena mmap errno=%d\n", errno); return 1; }
	control = open("/dev/ebpfos", O_RDWR);
	if (control < 0) { printf("no /dev/ebpfos errno=%d\n", errno); return 1; }

	count = build_forest(code, map_fd);
	memset(&attr, 0, sizeof(attr));
	memset(log_buffer, 0, sizeof(log_buffer));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insn_cnt = count;
	attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	/* The log of a program this size does not fit a fixed buffer, and a
	 * program that verifies must not be rejected for want of log space.
	 * Ask for the log only when there is a failure to report.
	 */
	forest = bpf(BPF_PROG_LOAD, &attr);
	if (forest < 0) {
		attr.log_buf = (unsigned long)log_buffer;
		attr.log_size = sizeof(log_buffer);
		attr.log_level = 1;
		forest = bpf(BPF_PROG_LOAD, &attr);
	}
	if (forest < 0) {
		printf("forest load insns=%u errno=%d\n%s\n", count, errno,
		       log_buffer);
		return 1;
	}
	printf("forest insns=%u subprograms=%d\n", count, SUBPROGRAMS);

	memset(context, 0, sizeof(context));
	for (runner = 0; runner < RUNNERS; runner++) {
		children[runner] = fork();
		if (children[runner] == 0) {
			for (;;) {
				union bpf_attr run = {0};

				run.test.prog_fd = forest;
				run.test.ctx_in = (unsigned long)context;
				run.test.ctx_size_in = sizeof(context);
				bpf(BPF_PROG_TEST_RUN, &run);
			}
		}
		if (children[runner] < 0) { printf("fork errno=%d\n", errno); return 1; }
	}

	for (placement = 0; placement < PLACEMENTS; placement++) {
		struct ebpfos_ioc_jit_place request = {0};

		request.version = EBPFOS_JIT_PLACE_VERSION;
		request.flags = EBPFOS_JIT_PLACE_F_NO_ARTIFACT;
		request.arena_map_fd = map_fd;
		request.prog_fd = forest;
		request.context = (unsigned long)context;
		request.context_size = sizeof(context);
		if (ioctl(control, EBPFOS_IOC_JIT_PLACE, &request)) {
			printf("place %d errno=%d\n", placement, errno);
			failures++;
			break;
		}
		if (request.retval != SUBPROGRAMS ||
		    request.functions != SUBPROGRAMS + 1) {
			printf("place %d functions=%u retval=%u\n", placement,
			       request.functions, request.retval);
			failures++;
			break;
		}
		if (!placement)
			printf("placed functions=%u jited=%u relocations=%u "
			       "exentries=%u retval=%u place_ns=%llu\n",
			       request.functions, request.jited_bytes,
			       request.relocations, request.exentries,
			       request.retval,
			       (unsigned long long)request.place_ns);
	}
	for (runner = 0; runner < RUNNERS; runner++)
		kill(children[runner], 9);
	printf("placements=%d runners=%d failures=%d\n", PLACEMENTS, RUNNERS,
	       failures);
	if (failures) { puts("JIT_PLACE_FOREST_CONCURRENT_FAIL"); return 1; }
	puts("JIT_PLACE_FOREST_CONCURRENT_PASS");
	return 0;
}
