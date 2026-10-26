// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
static int log_message(enum libbpf_print_level level,const char *format,va_list args) {
 return vfprintf(stderr,format,args);
}
int main(int argc,char **argv) {
 if(argc!=2 && argc!=3)return 2;
 libbpf_set_print(log_message);
 struct bpf_object *object=bpf_object__open_file(argv[1],NULL);
 if(libbpf_get_error(object))return 3;
 struct bpf_program *program=bpf_object__find_program_by_name(object,"scope_case");
 if(!program)return 4;
 bpf_program__set_type(program,BPF_PROG_TYPE_SYSCALL);
 if(argc==3 && !strcmp(argv[2],"component")) {
  struct bpf_map *map;
  bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT);
  // A component owns its maps. Keep this observation readable by lookup,
  // without an external writable mmap held by libbpf during program load.
  bpf_object__for_each_map(map,object)
   bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE);
 }
 if(bpf_object__load(object))return 5;
 LIBBPF_OPTS(bpf_test_run_opts,options);
 if(bpf_prog_test_run_opts(bpf_program__fd(program),&options)) {perror("test run");return 6;}
 unsigned int key=0;
 struct {unsigned long calls,mismatches;long actual,expected;} observed={0};
 int map=bpf_object__find_map_fd_by_name(object,".bss");
 if(map<0 || bpf_map_lookup_elem(map,&key,&observed))return 7;
 printf("calls,mismatches,actual,expected,retval\n%lu,%lu,%ld,%ld,%u\n",observed.calls,observed.mismatches,observed.actual,observed.expected,options.retval);
 return observed.calls!=2048 || observed.mismatches || observed.actual!=observed.expected || options.retval;
}
