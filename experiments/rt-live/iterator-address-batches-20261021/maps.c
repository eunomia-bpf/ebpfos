// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include "state.h"
static int exchange(int input,int output,struct request*q,struct response*r)
{
 unsigned key=0;memset(r,0,sizeof(*r));q->pid=getpid();
 if(bpf_map_update_elem(input,&key,q,BPF_ANY)||bpf_map_update_elem(output,&key,r,BPF_ANY)||syscall(SYS_getppid)<0||bpf_map_lookup_elem(output,&key,r)||r->calls!=1)return 1;return 0;
}
int main(void)
{
 union bpf_attr a;memset(&a,0,sizeof(a));a.map_type=BPF_MAP_TYPE_ARENA;a.max_entries=64;a.map_flags=BPF_F_MMAPABLE;
 int arena=syscall(SYS_bpf,BPF_MAP_CREATE,&a,sizeof(a));if(arena<0)return 10;
 void*base=mmap(0,64*4096,PROT_READ|PROT_WRITE,MAP_SHARED,arena,0);if(base==MAP_FAILED)return 11;
 char log[65536]={0};LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=1);
 struct bpf_object*object=bpf_object__open_file("/iterator.o",&options);if(libbpf_get_error(object))return 12;
 struct bpf_map*map=bpf_object__find_map_by_name(object,"arena");if(!map||bpf_map__reuse_fd(map,arena))return 13;
 if(bpf_object__load(object)){fprintf(stderr,"iterator load: %s\n",log);return 14;}
 struct bpf_program*program=bpf_object__find_program_by_name(object,"observe");if(!program)return 15;
 struct bpf_link*link=bpf_program__attach_raw_tracepoint(program,"sys_enter");if(libbpf_get_error(link))return 16;
 int input=bpf_object__find_map_fd_by_name(object,"requests"),output=bpf_object__find_map_fd_by_name(object,"responses");if(input<0||output<0)return 17;
 puts("kind,case,variant,start,end,errno,count,value0,value1,value2,value3");
 int starts[]={0,3,-2,INT_MIN,9,INT_MIN,INT_MAX-3},ends[]={0,7,1,INT_MIN+4,8,INT_MAX,INT_MAX};
 for(unsigned i=0;i<70;i++){
  unsigned variant=i%7;struct request q={.start=starts[variant],.end=ends[variant]};struct response r;
  if(exchange(input,output,&q,&r))return 18;
  int error=variant==4?EINVAL:variant==5?E2BIG:0;unsigned count=variant==0||error?0:variant==2||variant==6?3:4;
  if(r.result!=-error||r.count!=count){fprintf(stderr,"numeric %u result %d count %u\n",i,r.result,r.count);return 19;}
  for(unsigned j=0;j<4;j++)if(r.seen[j]!=(j<count?q.start+(int)j:0))return 20;
  printf("iterator,%u,%u,%d,%d,%d,%u,%d,%d,%d,%d\n",i,variant,q.start,q.end,error,r.count,r.seen[0],r.seen[1],r.seen[2],r.seen[3]);
 }
 uintptr_t addresses[32];
 for(unsigned i=0;i<32;i++){
  struct request q={.mode=1};struct response r;if(exchange(input,output,&q,&r))return 21;
  uintptr_t address=r.address;addresses[i]=address;
  if(address<(uintptr_t)base||address>(uintptr_t)base+63*4096||(address&4095)){fprintf(stderr,"arena allocation %u outside mapped range\n",i);return 22;}
  for(unsigned j=0;j<i;j++)if(address==addresses[j])return 23;
  volatile uint64_t*p=(void*)address;
  for(unsigned j=0;j<512;j++)if(p[j])return 24;
  for(unsigned j=0;j<512;j++)p[j]=100000ULL*i+j;
  for(unsigned j=0;j<512;j++)if(p[j]!=100000ULL*i+j)return 25;
  printf("arena,%u,1,0,0,0,512,1,1,1,0\n",i);
 }
 for(unsigned i=0;i<32;i++){
  struct request q={.mode=2,.address=addresses[i]};struct response r;if(exchange(input,output,&q,&r))return 26;
  printf("arena,%u,2,0,0,0,0,0,0,0,0\n",i);
 }
 if(bpf_link__destroy(link))return 27;bpf_object__close(object);if(munmap(base,64*4096)||close(arena))return 28;return 0;
}
