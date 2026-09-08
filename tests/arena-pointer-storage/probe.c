// SPDX-License-Identifier: MIT
/* Upstream storage-contract experiment; never used as an eBPFOS compiler. */
#include <linux/bpf.h>
#define I(c,d,s,o,i) ((struct bpf_insn){.code=(c),.dst_reg=(d),.src_reg=(s),.off=(o),.imm=(i)})
static char log_buffer[65536];
static struct bpf_insn compiled_operation[8];
static unsigned int compiled_count;
static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}
static int run_case(int arena, int cast_loaded)
{
	const unsigned long base = 1UL << 44;
	union bpf_attr attr = {0};
	struct bpf_insn code[16];
	struct bpf_prog_info info = {0};
	unsigned long *memory;
	int map, program, n = 0;
	attr.map_type = arena ? BPF_MAP_TYPE_ARENA : BPF_MAP_TYPE_ARRAY;
	attr.max_entries = 1;
	if (arena) {
		attr.map_flags = BPF_F_MMAPABLE;
		attr.map_extra = base;
	} else {
		attr.key_size = 4;
		attr.value_size = 4096;
	}
	map = bpf(BPF_MAP_CREATE, &attr);
	if (map < 0) { printf("map failed errno=%d\n", errno); return 1; }
	memory = arena ? mmap((void *)base, 4096, PROT_READ | PROT_WRITE,
		MAP_SHARED | MAP_FIXED, map, 0) : NULL;
	if (arena && memory == MAP_FAILED) { printf("mmap failed errno=%d\n", errno); return 1; }
	if (arena) { memory[0] = base + 16; memory[2] = 41; }
	code[n++] = I(BPF_LD|BPF_DW|BPF_IMM, 1,
		arena ? BPF_PSEUDO_MAP_FD : BPF_PSEUDO_MAP_VALUE, 0, map);
	code[n++] = I(0,0,0,0,0);
	if (arena) {
		code[n++] = I(BPF_LD|BPF_DW|BPF_IMM,1,0,0,(unsigned int)base);
		code[n++] = I(0,0,0,0,base >> 32);
		if (cast_loaded != 2)
			code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X,1,1,BPF_ADDR_SPACE_CAST,1);
	}
	if (cast_loaded == 2) {
		memcpy(&code[n],compiled_operation,compiled_count * sizeof(code[0]));
		n += compiled_count;
	} else {
	code[n++] = I(BPF_LDX|BPF_DW|BPF_MEM,1,1,0,0);
	if (cast_loaded)
		code[n++] = I(BPF_ALU64|BPF_MOV|BPF_X,1,1,BPF_ADDR_SPACE_CAST,1);
	code[n++] = I(BPF_LDX|BPF_W|BPF_MEM,0,1,0,0);
	code[n++] = I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,1);
	code[n++] = I(BPF_STX|BPF_W|BPF_MEM,1,0,0,0);
	code[n++] = I(BPF_JMP|BPF_EXIT,0,0,0,0);
	}
	memset(&attr,0,sizeof(attr));
	memset(log_buffer,0,sizeof(log_buffer));
	attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE;
	attr.insn_cnt = n; attr.insns = (unsigned long)code;
	attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer;
	attr.log_size = sizeof(log_buffer); attr.log_level = 1;
	program = bpf(BPF_PROG_LOAD, &attr);
	printf("case arena=%d cast_loaded=%d load_fd=%d errno=%d\n%s\n",
		arena,cast_loaded,program,program < 0 ? errno : 0,log_buffer);
	if (!arena || !cast_loaded) {
		if (program >= 0 || !strstr(log_buffer,"invalid mem access 'scalar'")) return 1;
	} else {
		if (program < 0) return 1;
		memset(&attr,0,sizeof(attr)); attr.info.bpf_fd = program;
		attr.info.info_len = sizeof(info); attr.info.info = (unsigned long)&info;
		if (bpf(BPF_OBJ_GET_INFO_BY_FD,&attr) || !info.jited_prog_len) return 1;
		printf("upstream_jited_bytes=%u\n",info.jited_prog_len);
		memset(&attr,0,sizeof(attr)); attr.test.prog_fd = program;
		if (bpf(BPF_PROG_TEST_RUN, &attr)) { printf("test-run failed errno=%d\n",errno); return 1; }
		printf("executed retval=%u memory=%lu expected=42\n",attr.test.retval,memory[2]);
		if (attr.test.retval != 42 || memory[2] != 42) return 1;
	}
	if (program >= 0) close(program);
	if (arena) munmap(memory,4096);
	close(map);
	return 0;
}
int main(int argc, char **argv)
{
	struct stat status;
	int fd;
	if (argc != 2 || (fd = open(argv[1], O_RDONLY)) < 0 ||
	    fstat(fd,&status) || status.st_size <= 0 ||
	    status.st_size > (long)sizeof(compiled_operation) || status.st_size % 8 ||
	    read(fd,compiled_operation,status.st_size) != status.st_size) return 1;
	close(fd);
	compiled_count = status.st_size / 8;
	if (run_case(0,0) || run_case(1,0) || run_case(1,1) || run_case(1,2)) return 1;
	puts("ARENA_POINTER_STORAGE_EXECUTION_PASS");
	return 0;
}
