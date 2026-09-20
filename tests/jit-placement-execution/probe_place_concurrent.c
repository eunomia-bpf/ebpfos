// SPDX-License-Identifier: MIT
/* Is a placed image safe to free while someone else is still inside it?
 *
 * The placement swaps a program onto its copy, runs it, swaps it back and frees
 * the copy. Nothing in that sequence stops another thread that read bpf_func
 * before the swap back from still executing those bytes when they are freed. On
 * a four-vCPU guest that window is not theoretical, so this probe keeps the
 * program running on every other CPU while the placement happens over and over.
 */
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
#define ARENA_BASE (1UL << 44)
#define ARENA_PAGES 16
#define CONTEXT_BYTES 64
#define RUNNERS 3
#define PLACEMENTS 200

static char log_buffer[1 << 16];

static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int build_worker(struct bpf_insn *c, int map_fd)
{
	int n = 0;

	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 6, BPF_PSEUDO_MAP_FD, 0, map_fd);
	c[n++] = I(0,0,0,0,0);
	c[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 6, 0, 0, (unsigned int)ARENA_BASE);
	c[n++] = I(0,0,0,0, ARENA_BASE >> 32);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 6, 6, BPF_ADDR_SPACE_CAST, 1);
	c[n++] = I(BPF_LDX|BPF_DW|BPF_MEM, 7, 6, 0, 0);	/* faults into its fixup */
	c[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_ktime_get_ns);
	c[n++] = I(BPF_ALU64|BPF_MOV|BPF_X, 0, 7, 0, 0);
	c[n++] = I(BPF_ALU64|BPF_ADD|BPF_K, 0, 0, 0, 1);
	c[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	return n;
}

int main(void)
{
	union bpf_attr attr;
	struct bpf_insn code[24];
	unsigned char context[CONTEXT_BYTES];
	unsigned long *arena;
	int control, map_fd, worker, runner, placement, failures = 0;
	int children[RUNNERS];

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

	memset(&attr, 0, sizeof(attr));
	memset(log_buffer, 0, sizeof(log_buffer));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insn_cnt = build_worker(code, map_fd);
	attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer;
	attr.log_size = sizeof(log_buffer);
	attr.log_level = 1;
	worker = bpf(BPF_PROG_LOAD, &attr);
	if (worker < 0) {
		printf("load errno=%d\n%s\n", errno, log_buffer);
		return 1;
	}

	memset(context, 0, sizeof(context));
	for (runner = 0; runner < RUNNERS; runner++) {
		children[runner] = fork();
		if (children[runner] == 0) {
			/* keep entering the program, whichever image it is on */
			for (;;) {
				union bpf_attr run = {0};

				run.test.prog_fd = worker;
				run.test.ctx_in = (unsigned long)context;
				run.test.ctx_size_in = sizeof(context);
				bpf(BPF_PROG_TEST_RUN, &run);
			}
		}
		if (children[runner] < 0) {
			printf("fork errno=%d\n", errno);
			return 1;
		}
	}

	for (placement = 0; placement < PLACEMENTS; placement++) {
		struct ebpfos_ioc_jit_place request = {0};

		request.version = EBPFOS_JIT_PLACE_VERSION;
		request.flags = EBPFOS_JIT_PLACE_F_NO_ARTIFACT;
		request.arena_map_fd = map_fd;
		request.prog_fd = worker;
		request.context = (unsigned long)context;
		request.context_size = sizeof(context);
		if (ioctl(control, EBPFOS_IOC_JIT_PLACE, &request)) {
			printf("place %d failed errno=%d\n", placement, errno);
			failures++;
			break;
		}
		if (request.retval != 1) {
			printf("place %d retval=%u\n", placement, request.retval);
			failures++;
			break;
		}
	}
	for (runner = 0; runner < RUNNERS; runner++)
		kill(children[runner], 9);
	printf("placements=%d runners=%d failures=%d\n", PLACEMENTS, RUNNERS,
	       failures);
	if (failures) {
		puts("JIT_PLACE_CONCURRENT_FAIL");
		return 1;
	}
	puts("JIT_PLACE_CONCURRENT_PASS");
	return 0;
}
