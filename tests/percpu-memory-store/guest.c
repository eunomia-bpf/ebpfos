// SPDX-License-Identifier: MIT
/* Execute production per-CPU store lowering against an upstream array map. */
#include <linux/bpf.h>
static char log_buffer[65536];
static unsigned long values[512];
static int bpf(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf,command,attr,sizeof(*attr));
}
int main(int argc, char **argv)
{
	struct bpf_insn code[128];
	struct stat status;
	struct bpf_prog_info info = {0};
	union bpf_attr attr = {0};
	unsigned int key = 0;
	int input, map, program;
	unsigned int index, relocated = 0, atomic_updates = 0;
	if (argc != 2 || (input = open(argv[1],O_RDONLY)) < 0 ||
	    fstat(input,&status) || status.st_size <= 0 ||
	    status.st_size > (long)sizeof(code) || status.st_size % 8 ||
	    read(input,code,status.st_size) != status.st_size) return 1;
	close(input);
	attr.map_type = BPF_MAP_TYPE_ARRAY; attr.max_entries = 1;
	attr.key_size = 4; attr.value_size = sizeof(values);
	map = bpf(BPF_MAP_CREATE,&attr);
	if (map < 0) return 1;
	for (index = 0; index < status.st_size / sizeof(code[0]); index++) {
		if (code[index].code == 0xc3 || code[index].code == 0xdb) atomic_updates++;
		if (code[index].code == (BPF_LD|BPF_DW|BPF_IMM) &&
		    code[index].src_reg == BPF_PSEUDO_MAP_VALUE) {
			if (code[index].imm != 1) return 1;
			code[index].imm = map; relocated++;
		}
	}
	if (atomic_updates ? (atomic_updates != 8 || relocated != 16) : relocated != 1) return 1;
	memset(&attr,0,sizeof(attr)); attr.prog_type = BPF_PROG_TYPE_SYSCALL;
	attr.prog_flags = BPF_F_SLEEPABLE; attr.insns = (unsigned long)code;
	attr.insn_cnt = status.st_size / sizeof(code[0]); attr.license = (unsigned long)"GPL";
	attr.log_buf = (unsigned long)log_buffer; attr.log_size = sizeof(log_buffer); attr.log_level = 1;
	program = bpf(BPF_PROG_LOAD,&attr);
	printf("load_fd=%d errno=%d\n%s\n",program,program < 0 ? errno : 0,log_buffer);
	if (program < 0) return 1;
	memset(&attr,0,sizeof(attr)); attr.info.bpf_fd = program;
	attr.info.info_len = sizeof(info); attr.info.info = (unsigned long)&info;
	if (bpf(BPF_OBJ_GET_INFO_BY_FD,&attr) || !info.jited_prog_len) return 1;
	memset(&attr,0,sizeof(attr)); attr.test.prog_fd = program;
	if (bpf(BPF_PROG_TEST_RUN,&attr) || attr.test.retval != (atomic_updates ? 0xffffffffU : 41)) return 1;
	memset(&attr,0,sizeof(attr)); attr.map_fd = map;
	attr.key = (unsigned long)&key; attr.value = (unsigned long)values;
	if (bpf(BPF_MAP_LOOKUP_ELEM,&attr)) return 1;
	for (index = 0; index < 512; index++) {
		unsigned long expected = index == 24 ? 41UL : 0UL;
		if (atomic_updates) {
			expected = 0;
			if (index == 24 || index == 26) expected = 0x5555555500000029UL;
			if (index == 28 || index == 30) expected = 41;
			if (index == 32) expected = 0x5555555500000000UL;
			if (index == 34) expected = 0x55555555ffffffffUL;
			if (index == 38) expected = ~0UL;
		}
		if (values[index] != expected) return 1;
	}
	printf("atomic_updates=%u width32_neighbors_preserved=true\n",atomic_updates);
	printf("upstream_jited_bytes=%u cpu_offset=192 value=%lu other_bytes_unchanged=true\n",
		info.jited_prog_len,values[24]);
	puts("PERCPU_MEMORY_STORE_EXECUTION_PASS");
	return 0;
}
