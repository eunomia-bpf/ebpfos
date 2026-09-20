// SPDX-License-Identifier: MIT
/* Does a verified program still do its job when it runs from somewhere else?
 *
 * The kernel copies a live program's own JIT output to a second address, rebinds
 * the displacements the move changes, rebuilds its fault fixups there, and runs
 * it from the copy. This probe checks the two things that matter: the placed run
 * produces the same result and the same memory effect as the original, and a
 * fault at the placed address still lands in the fixup instead of taking the
 * machine down.
 */
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
#define ARENA_BASE (1UL << 44)
#define ARENA_PAGES 16
#define WILD_OFFSET (8UL << 20)	/* inside the arena window, never mapped */
#define CONTEXT_BYTES 64

static char log_buffer[1 << 16];
static int failures;

static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int emit_arena(struct bpf_insn *c, int n, int map_fd, int reg)
{
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, reg, BPF_PSEUDO_MAP_FD, 0, map_fd);
	c[n++] = I(0,0,0,0,0);
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, reg, 0, 0, (unsigned int)ARENA_BASE);
	c[n++] = I(0,0,0,0, ARENA_BASE >> 32);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, reg, reg, BPF_ADDR_SPACE_CAST, 1);
	return n;
}

/* Reads a word out of the arena, calls a helper, writes a witness back, and
 * returns a value derived from what it read. Every one of those exercises a
 * recorded operand: the arena base in the prologue, the map immediate, the
 * helper displacement, and the fault fixup for the load. */
static int build_worker(struct bpf_insn *c, int map_fd, unsigned long wild)
{
	int n = 0;

	n = emit_arena(c, n, map_fd, 6);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 1, 6, 0, 0);
	if (wild)
		c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 1, 0, 0, (int)wild);
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 7, 1, 0, 0);	/* the faulting load */
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ktime_get_ns);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 8, 7, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 8, 0, 0, 1);
	c[n++] = I(BPF_STX|BPF_DW|BPF_MEM, 6, 8, 8, 0);	/* witness */
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 0, 8, 0, 0);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

static int load_program(const char *name, struct bpf_insn *code, int n)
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
	if (program < 0) {
		printf("%s load failed errno=%d\n%s\n", name, errno, log_buffer);
		failures++;
	}
	return program;
}

static int place_and_run(int control, int prog_fd, int arena_fd,
			 unsigned char *context,
			 struct ebpfos_ioc_jit_place *out)
{
	struct ebpfos_ioc_jit_place request = {0};

	request.version = EBPFOS_JIT_PLACE_VERSION;
	/* This probe holds the programs itself rather than an export of them,
	 * so it asks for the unauthenticated form explicitly, and names the
	 * arena the placed code must run against.
	 */
	request.flags = EBPFOS_JIT_PLACE_F_NO_ARTIFACT;
	request.arena_map_fd = arena_fd;
	request.prog_fd = prog_fd;
	request.context = (unsigned long)context;
	request.context_size = CONTEXT_BYTES;
	if (ioctl(control, EBPFOS_IOC_JIT_PLACE, &request)) {
		printf("place failed errno=%d\n", errno);
		return -1;
	}
	*out = request;
	return 0;
}

int main(void)
{
	union bpf_attr attr;
	struct ebpfos_ioc_jit_place placed = {0}, wild_placed = {0};
	struct bpf_insn code[48];
	unsigned char context[CONTEXT_BYTES];
	unsigned long *arena;
	int control, map_fd, worker, wild, n;
	unsigned int baseline;

	memset(&attr, 0, sizeof(attr));
	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = ARENA_PAGES;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = ARENA_BASE;
	map_fd = bpf(BPF_MAP_CREATE, &attr);
	if (map_fd < 0) { printf("arena create errno=%d\n", errno); return 1; }
	/* an arena created with a fixed user base is mapped whole or not at all */
	arena = mmap((void *)ARENA_BASE, ARENA_PAGES * 4096,
		     PROT_READ | PROT_WRITE, MAP_SHARED | MAP_FIXED, map_fd, 0);
	if (arena == MAP_FAILED) { printf("arena mmap errno=%d\n", errno); return 1; }
	control = open("/dev/ebpfos", O_RDWR);
	if (control < 0) { printf("no /dev/ebpfos errno=%d\n", errno); return 1; }

	memset(context, 0, sizeof(context));
	arena[0] = 0x4000;
	arena[1] = 0;
	n = build_worker(code, map_fd, 0);
	worker = load_program("worker", code, n);
	if (worker < 0) return 1;

	/* what it does where the JIT put it */
	memset(&attr, 0, sizeof(attr));
	attr.test.prog_fd = worker;
	attr.test.ctx_in = (unsigned long)context;
	attr.test.ctx_size_in = sizeof(context);
	if (bpf(BPF_PROG_TEST_RUN, &attr)) {
		printf("baseline run errno=%d\n", errno);
		return 1;
	}
	baseline = attr.test.retval;
	printf("baseline retval=%u witness=%lx\n", baseline, arena[1]);
	if (baseline != 0x4001 || arena[1] != 0x4001) {
		puts("JIT_PLACE_FAIL: the program did not do its job in place");
		failures++;
	}

	/* and what it does somewhere else */
	arena[1] = 0;
	if (place_and_run(control, worker, map_fd, context, &placed)) return 1;
	printf("placed source=%llx placed=%llx bytes=%u relocations=%u "
	       "exentries=%u retval=%u witness=%lx\n",
	       (unsigned long long)placed.source_address,
	       (unsigned long long)placed.placed_address, placed.jited_bytes,
	       placed.relocations, placed.exentries, placed.retval, arena[1]);
	if (placed.placed_address == placed.source_address) {
		puts("JIT_PLACE_FAIL: the copy did not move");
		failures++;
	}
	if (placed.retval != baseline || arena[1] != 0x4001) {
		puts("JIT_PLACE_FAIL: the placed run differs from the original");
		failures++;
	}
	if (placed.relocations < 2 || !placed.exentries) {
		puts("JIT_PLACE_FAIL: the program carried nothing to rebind");
		failures++;
	}

	/* a fault at the placed address must land in the rebuilt fixup */
	arena[1] = 0;
	n = build_worker(code, map_fd, WILD_OFFSET);
	wild = load_program("wild", code, n);
	if (wild < 0) return 1;
	if (place_and_run(control, wild, map_fd, context, &wild_placed)) return 1;
	printf("wild placed=%llx retval=%u witness=%lx exentries=%u\n",
	       (unsigned long long)wild_placed.placed_address,
	       wild_placed.retval, arena[1], wild_placed.exentries);
	if (wild_placed.retval != 1 || arena[1] != 1) {
		puts("JIT_PLACE_FAIL: the fault did not land in the placed fixup");
		failures++;
	}

	if (failures) {
		printf("JIT_PLACE_PROBE_FAIL failures=%d\n", failures);
		return 1;
	}
	puts("JIT_PLACE_PROBE_PASS");
	return 0;
}
