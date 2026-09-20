// SPDX-License-Identifier: MIT
/* A tail call's target array and counter are addresses the emitting kernel
 * baked into the image, and no table describes them. A placement must refuse a
 * program that contains one rather than move those bytes and hope.
 */
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
#define CONTEXT_BYTES 64

static char log_buffer[1 << 16];

static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int load(const char *name, struct bpf_insn *code, int n)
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
	if (program < 0)
		printf("%s load errno=%d log=%s\n", name, errno, log_buffer);
	return program;
}

int main(void)
{
	union bpf_attr attr;
	struct ebpfos_ioc_jit_place request = {0};
	struct bpf_insn code[16];
	unsigned char context[CONTEXT_BYTES];
	int control, array, target, caller, n, key = 0;

	control = open("/dev/ebpfos", O_RDWR);
	if (control < 0) { printf("no /dev/ebpfos errno=%d\n", errno); return 1; }

	n = 0;
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 7);
	code[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	target = load("target", code, n);
	if (target < 0) return 1;

	memset(&attr, 0, sizeof(attr));
	attr.map_type = BPF_MAP_TYPE_PROG_ARRAY;
	attr.key_size = 4;
	attr.value_size = 4;
	attr.max_entries = 1;
	array = bpf(BPF_MAP_CREATE, &attr);
	if (array < 0) { printf("prog array errno=%d\n", errno); return 1; }
	memset(&attr, 0, sizeof(attr));
	attr.map_fd = array;
	attr.key = (unsigned long)&key;
	attr.value = (unsigned long)&target;
	if (bpf(BPF_MAP_UPDATE_ELEM, &attr)) {
		printf("prog array update errno=%d\n", errno);
		return 1;
	}

	n = 0;
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 2, BPF_PSEUDO_MAP_FD, 0, array);
	code[n++] = I(0,0,0,0,0);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 3, 0, 0, 0);
	code[n++] = I(BPF_JMP|BPF_CALL, 0, 0, 0, BPF_FUNC_tail_call);
	code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 1);
	code[n++] = I(BPF_JMP|BPF_EXIT, 0, 0, 0, 0);
	caller = load("caller", code, n);
	if (caller < 0) {
		puts("JIT_PLACE_TAILCALL_SKIP: this program type cannot tail call");
		return 0;
	}

	memset(context, 0, sizeof(context));
	request.version = EBPFOS_JIT_PLACE_VERSION;
	request.flags = EBPFOS_JIT_PLACE_F_NO_ARTIFACT;
	request.arena_map_fd = -1;
	request.prog_fd = caller;
	request.context = (unsigned long)context;
	request.context_size = sizeof(context);
	if (!ioctl(control, EBPFOS_IOC_JIT_PLACE, &request)) {
		printf("placed a tail call: functions=%u relocations=%u retval=%u\n",
		       request.functions, request.relocations, request.retval);
		puts("JIT_PLACE_TAILCALL_FAIL: the placement moved bytes nothing describes");
		return 1;
	}
	printf("refused errno=%d\n", errno);
	if (errno != EOPNOTSUPP) {
		puts("JIT_PLACE_TAILCALL_FAIL: refused for the wrong reason");
		return 1;
	}
	puts("JIT_PLACE_TAILCALL_PASS");
	return 0;
}
