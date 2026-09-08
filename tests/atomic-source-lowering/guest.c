// SPDX-License-Identifier: MIT
/* Execute source-lowered atomics and check both returned conditions and state. */
#include <linux/bpf.h>
static char log_buffer[65536];
static unsigned long values[512] = {7, 4};
static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf,command,attr,sizeof(*attr));
}
int main(int argc, char **argv)
{
	struct bpf_insn code[512];
	struct stat status;
	struct bpf_prog_info info = {0};
	union bpf_attr attr = {0};
	unsigned int key = 0, relocated = 0;
	int input, map, program;
	if (argc != 2 || (input = open(argv[1],O_RDONLY)) < 0 ||
	    fstat(input,&status) || status.st_size <= 0 || status.st_size > (long)sizeof(code) ||
	    status.st_size % 8 || read(input,code,status.st_size) != status.st_size) return 1;
	close(input);
	attr.map_type = BPF_MAP_TYPE_ARRAY; attr.max_entries = 1;
	attr.key_size = 4; attr.value_size = sizeof(values);
	map = bpf(BPF_MAP_CREATE,&attr);
	if (map < 0) return 1;
	for (unsigned int i=0; i<status.st_size/sizeof(code[0]); i++) {
		if (code[i].code == (BPF_LD|BPF_DW|BPF_IMM) && code[i].src_reg == BPF_PSEUDO_MAP_VALUE) {
			if (code[i].imm != 1) return 1;
			code[i].imm = map; relocated++;
		}
	}
	if (relocated != 1) return 1;
	memset(&attr,0,sizeof(attr)); attr.map_fd = map;
	attr.key = (unsigned long)&key; attr.value = (unsigned long)values;
	if (bpf(BPF_MAP_UPDATE_ELEM,&attr)) return 1;
	memset(&attr,0,sizeof(attr)); attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE; attr.insns = (unsigned long)code;
	attr.insn_cnt = status.st_size/sizeof(code[0]); attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer; attr.log_size = sizeof(log_buffer); attr.log_level = 1;
	program = bpf(BPF_PROG_LOAD,&attr);
	printf("load_fd=%d errno=%d\n%s\n",program,program < 0 ? errno : 0,log_buffer);
	if (program < 0) return 1;
	memset(&attr,0,sizeof(attr)); attr.info.bpf_fd = program;
	attr.info.info_len = sizeof(info); attr.info.info = (unsigned long)&info;
	if (bpf(BPF_OBJ_GET_INFO_BY_FD,&attr) || !info.jited_prog_len) return 1;
	for (unsigned int choice=0; choice<2; choice++) {
		memset(values,0,sizeof(values));
		values[0] = 7; values[1] = 4; values[2] = choice;
		memset(&attr,0,sizeof(attr)); attr.map_fd = map;
		attr.key = (unsigned long)&key; attr.value = (unsigned long)values;
		if (bpf(BPF_MAP_UPDATE_ELEM,&attr)) return 1;
		memset(&attr,0,sizeof(attr)); attr.test.prog_fd = program;
		if (bpf(BPF_PROG_TEST_RUN,&attr) || attr.test.retval != 1) return 1;
		memset(&attr,0,sizeof(attr)); attr.map_fd = map;
		attr.key = (unsigned long)&key; attr.value = (unsigned long)values;
		if (bpf(BPF_MAP_LOOKUP_ELEM,&attr) || values[0] != 9 || values[1] != 7 ||
		    values[2] != choice || values[3] != (choice ? 23 : 17)) return 1;
		for (unsigned int i=4; i<512; i++) if (values[i]) return 1;
		printf("branch=%u marker=%lu retval=1 atomic64=9 atomic32=7\n",choice,values[3]);
	}
	printf("upstream_jited_bytes=%u atomic64=9 atomic32=7 conditions=correct\n", info.jited_prog_len);
	puts("LLVM_SOURCE_ATOMIC_EXECUTION_PASS");
	return 0;
}
