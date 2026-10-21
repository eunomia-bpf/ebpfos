// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
struct request {uint32_t pid,ready;int64_t result;uint32_t calls;};
int main(void)
{
 char log[65536]={0};LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=1);
 struct bpf_object*object=bpf_object__open_file("/query.o",&options);if(libbpf_get_error(object))return 1;
 if(bpf_object__load(object)){fprintf(stderr,"BTF query load: %s\n",log);return 2;}
 struct bpf_program*program=bpf_object__find_program_by_name(object,"query");if(!program)return 3;
 int input=bpf_object__find_map_fd_by_name(object,"requests");if(input<0)return 5;
 puts("case,calls,type_found,module_fd");unsigned key=0;
 for(unsigned i=0;i<50;i++){
  struct request q={.pid=getpid(),.ready=1};LIBBPF_OPTS(bpf_test_run_opts,test);if(bpf_map_update_elem(input,&key,&q,BPF_ANY)||bpf_prog_test_run_opts(bpf_program__fd(program),&test)||test.retval||bpf_map_lookup_elem(input,&key,&q))return 6;
  if(q.calls!=1||q.ready||q.result<0||(uint32_t)q.result==0){fprintf(stderr,"BTF query %u result %lld calls %u\n",i,(long long)q.result,q.calls);return 7;}
  if((uint64_t)q.result>>32)return 8;
  printf("%u,1,1,0\n",i);
 }
 bpf_object__close(object);return 0;
}
