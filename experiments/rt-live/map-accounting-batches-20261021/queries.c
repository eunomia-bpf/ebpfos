// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include "state.h"
int main(void)
{
 char log[65536]={0};LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=1);
 struct bpf_object*object=bpf_object__open_file("/query.o",&options);if(libbpf_get_error(object))return 1;
 if(bpf_object__load(object)){fprintf(stderr,"query load: %s\n",log);return 2;}
 struct bpf_program*program=bpf_object__find_program_by_name(object,"observe");if(!program)return 3;
 struct bpf_link*link=bpf_program__attach_raw_tracepoint(program,"sys_enter");if(libbpf_get_error(link))return 4;
 int input=bpf_object__find_map_fd_by_name(object,"requests"),output=bpf_object__find_map_fd_by_name(object,"responses");if(input<0||output<0)return 5;
 puts("case,variant,errno,is_rdonly,size");unsigned key=0,sizes[]={0,1,16,32};
 for(unsigned i=0;i<50;i++){
  unsigned variant=i%5;struct request q={.pid=getpid(),.variant=variant};struct response r;memset(&r,0,sizeof(r));
  if(bpf_map_update_elem(input,&key,&q,BPF_ANY)||bpf_map_update_elem(output,&key,&r,BPF_ANY)||syscall(SYS_getppid)<0||bpf_map_lookup_elem(output,&key,&r))return 6;
  uint64_t size=variant==4?(uint64_t)-EINVAL:sizes[variant];
  if(r.calls!=1||r.result!=(variant==4?-EINVAL:0)||r.is_rdonly||r.size!=size){fprintf(stderr,"query %u result %d readonly %u size %llu calls %u\n",i,r.result,r.is_rdonly,(unsigned long long)r.size,r.calls);return 7;}
  printf("%u,%u,%d,%u,%llu\n",i,variant,-r.result,r.is_rdonly,(unsigned long long)r.size);
 }
 if(bpf_link__destroy(link))return 8;bpf_object__close(object);return 0;
}
