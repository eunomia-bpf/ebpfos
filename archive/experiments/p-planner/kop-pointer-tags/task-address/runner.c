// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

struct state { uint64_t mask, tagged, native_address, scalar_address; uint32_t pid, pad; };

static int native_hits(int fd)
{
	struct bpf_prog_info info = {};
	uint32_t size = sizeof(info);
	const unsigned char prefix[] = {0x65,0x48,0x8b,0x04,0x25};
	if (bpf_obj_get_info_by_fd(fd,&info,&size) || !info.jited_prog_len) return -1;
	uint32_t bytes=info.jited_prog_len;
	unsigned char *code = calloc(bytes,1);
	if (!code) return -1;
	memset(&info,0,sizeof(info));
	info.jited_prog_len=bytes;
	info.jited_prog_insns = (uintptr_t)code;
	if (bpf_obj_get_info_by_fd(fd,&info,&size)) { free(code); return -1; }
	int hits=0;
	for (unsigned i=0;i+sizeof(prefix)<=info.jited_prog_len;i++)
		if (!memcmp(code+i,prefix,sizeof(prefix))) hits++;
	free(code); return hits;
}

static int probe(const char *path, int bound)
{
	char *log = calloc(1,1<<20);
	LIBBPF_OPTS(bpf_object_open_opts, options, .kernel_log_buf=log,
		.kernel_log_size=1<<20, .kernel_log_level=2);
	struct bpf_object *object=bpf_object__open_file(path,&options);
	if (!log || libbpf_get_error(object)) return 1;
	struct bpf_program *program=bpf_object__next_program(object,NULL);
	if (!program) return 1;
	bpf_program__set_type(program,BPF_PROG_TYPE_SYSCALL);
	bpf_program__set_flags(program,BPF_F_SLEEPABLE);
	int rc=bpf_object__load(object);
	printf("TASK_ADDRESS_LOAD bound=%d rc=%d\n%s\n",bound,rc,log);
	if (rc) return 1;
	int fd=bpf_program__fd(program), map_fd=-1;
	struct bpf_map *map;
	bpf_object__for_each_map(map,object)
		if (bpf_map__is_internal(map) && bpf_map__value_size(map)==sizeof(struct state))
			map_fd=bpf_map__fd(map);
	if (map_fd<0) return 1;
	int hits=native_hits(fd);
	printf("TASK_ADDRESS_NATIVE_HITS bound=%d hits=%d\n",bound,hits);
	if (hits!=bound) return 1;
	uint32_t key=0;
	for (int cpu=0;cpu<4;cpu++) {
		cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(cpu,&affinity);
		if (sched_setaffinity(0,sizeof(affinity),&affinity)) return 1;
		for (unsigned mask=1;mask<=7;mask=mask*2+1) {
			for (int round=0;round<16;round++) {
				struct state state={.mask=mask};
				LIBBPF_OPTS(bpf_test_run_opts, run);
				if (bpf_map_update_elem(map_fd,&key,&state,BPF_ANY) ||
				    bpf_prog_test_run_opts(fd,&run) || run.retval ||
				    bpf_map_lookup_elem(map_fd,&key,&state)) return 1;
				if (!state.native_address || state.native_address!=state.scalar_address ||
				    state.tagged!=(state.native_address|mask) || state.pid!=(uint32_t)getpid()) {
					printf("TASK_ADDRESS_FAIL bound=%d cpu=%d mask=%u round=%d native=%llx scalar=%llx tagged=%llx pid=%u expected_pid=%d\n",
					       bound,cpu,mask,round,(unsigned long long)state.native_address,
					       (unsigned long long)state.scalar_address,(unsigned long long)state.tagged,state.pid,getpid());
					return 1;
				}
			}
			printf("TASK_ADDRESS_CPU_PASS bound=%d cpu=%d mask=%u rounds=16\n",bound,cpu,mask);
		}
	}
	bpf_object__close(object);free(log);return 0;
}

int main(int argc,char **argv)
{
	if (argc==3 && !strcmp(argv[1],"--btf")) {
		struct btf *btf=btf__parse(argv[2],NULL);
		if (libbpf_get_error(btf)) return 1;
		int id=btf__find_by_name_kind(btf,"bpf_ebpfos_kop_current_task",BTF_KIND_FUNC);
		int task=btf__find_by_name_kind(btf,"task_struct",BTF_KIND_STRUCT);
		if (id<=0 || task<=0) return 1;
		const struct btf_type *type=btf__type_by_id(btf,task);
		const struct btf_member *member=btf_members(type);
		for (int i=0;i<btf_vlen(type);i++)
			if (!strcmp(btf__name_by_offset(btf,member[i].name_off),"pid")) {
				printf("%d %u\n",id,btf_member_bit_offset(type,i)/8);btf__free(btf);return 0;
			}
		return 1;
	}
	if (argc!=3) return 1;
	if (probe(argv[1],0) || probe(argv[2],1)) return 1;
	puts("TASK_ADDRESS_PROBE_PASS");return 0;
}
