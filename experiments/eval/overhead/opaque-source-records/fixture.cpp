// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <vector>
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 bpf_object *object=bpf_object__open_file(argv[1],nullptr);
 if(libbpf_get_error(object))return 3;
 bpf_program *program=bpf_object__find_program_by_name(object,"fixture");
 if(!program)return 4;
 bpf_program__set_type(program,BPF_PROG_TYPE_SYSCALL);
 bpf_program__set_flags(program,BPF_F_SLEEPABLE);
 std::vector<char> log(8<<20);bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,1);
 int rc=bpf_object__load(object);
 FILE *f=fopen("/output/verifier.log","w");if(f){fputs(log.data(),f);fclose(f);}
 if(rc){fprintf(stderr,"load rc=%d errno=%d\n%s\n",rc,errno,log.data());return 5;}
 bpf_prog_info info{};unsigned info_bytes=sizeof(info);
 if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&info_bytes)||!info.btf_id)return 6;
 LIBBPF_OPTS(bpf_test_run_opts,run);
 rc=bpf_prog_test_run_opts(bpf_program__fd(program),&run);
 uint64_t counter=0;bool found=false;
 bpf_map *map;bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map)&&strstr(bpf_map__name(map),".bss")) {
  unsigned key=0;if(bpf_map__value_size(map)==sizeof(counter)&&!bpf_map_lookup_elem(bpf_map__fd(map),&key,&counter))found=true;
 }
 printf("form,records,result,producer_calls,btf_id\ncompiled,1025,%u,%llu,%u\n",run.retval,(unsigned long long)counter,info.btf_id);
 bpf_object__close(object);
 return rc || run.retval || !found || counter!=1025;
}
