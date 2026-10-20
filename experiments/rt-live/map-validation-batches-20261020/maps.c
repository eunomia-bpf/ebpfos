// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include "state.h"
static int call(enum bpf_cmd command,union bpf_attr*a){return syscall(SYS_bpf,command,a,sizeof(*a));}
int main(void)
{
 puts("kind,case,variant,words,errno,count,bit0,bit1,bit2,bit3");
 for(unsigned i=0;i<64;i++){
  unsigned variant=i%8;union bpf_attr a;memset(&a,0,sizeof(a));a.map_type=BPF_MAP_TYPE_STRUCT_OPS;a.key_size=4;a.value_size=64;a.max_entries=1;a.btf_vmlinux_value_type_id=1;
  if(variant==0)a.key_size=8;if(variant==1)a.max_entries=0;if(variant==2)a.max_entries=2;if(variant==3)a.map_flags=BPF_F_NO_PREALLOC;if(variant==4)a.btf_vmlinux_value_type_id=0;
  if(variant==5)a.map_flags=BPF_F_LINK;if(variant==6)a.map_flags=BPF_F_VTYPE_BTF_OBJ_FD;if(variant==7)a.map_flags=BPF_F_LINK|BPF_F_VTYPE_BTF_OBJ_FD;
  if(variant>=6)a.value_type_btf_obj_fd=UINT32_MAX;
  errno=0;int fd=call(BPF_MAP_CREATE,&a),error=fd<0?errno:0;
  int expected=variant<5?EINVAL:variant==5?524:EBADF;
  if(fd>=0||error!=expected){fprintf(stderr,"struct ops case %u errno %d expected %d\n",i,error,expected);if(fd>=0)close(fd);return 10;}
  printf("operations,%u,%u,0,%d,0,0,0,0,0\n",i,variant,error);
 }
 char log[65536]={0};LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=1);
 struct bpf_object*object=bpf_object__open_file("/iterator.o",&options);if(libbpf_get_error(object))return 11;
 if(bpf_object__load(object)){fprintf(stderr,"iterator load: %s\n",log);return 12;}
 struct bpf_program*program=bpf_object__find_program_by_name(object,"observe");if(!program)return 13;
 struct bpf_link*link=bpf_program__attach_raw_tracepoint(program,"sys_enter");if(libbpf_get_error(link))return 14;
 int input=bpf_object__find_map_fd_by_name(object,"requests"),output=bpf_object__find_map_fd_by_name(object,"responses");if(input<0||output<0)return 15;
 unsigned sizes[]={0,1,2,64,511,512},key=0;
 for(unsigned i=0;i<60;i++){
  unsigned variant=i%6,words=sizes[variant];struct request q;memset(&q,0,sizeof(q));q.pid=getpid();q.words=words;q.bits[0]=1ULL|(1ULL<<63);q.bits[1]=1;
  if(words>1&&words<=511)q.bits[words-1]|=1ULL<<63;
  struct response empty;memset(&empty,0,sizeof(empty));if(bpf_map_update_elem(input,&key,&q,BPF_ANY)||bpf_map_update_elem(output,&key,&empty,BPF_ANY))return 16;
  if(syscall(SYS_getppid)<0)return 17;struct response r;if(bpf_map_lookup_elem(output,&key,&r))return 18;
  int expected=words==0?-EINVAL:words==512?-E2BIG:0;unsigned count=expected?0:words==1?2:4;
  if(r.result!=expected||r.count!=count||r.calls!=1){fprintf(stderr,"iterator %u result %d count %u calls %u\n",words,r.result,r.count,r.calls);return 19;}
  if(count&&(r.seen[0]!=0||r.seen[1]!=63))return 20;
  if(count==4&&(r.seen[2]!=64||r.seen[3]!=words*64-1))return 21;
  printf("iterator,%u,%u,%u,%d,%u,%u,%u,%u,%u\n",i,variant,words,-r.result,r.count,r.seen[0],r.seen[1],r.seen[2],r.seen[3]);
 }
 if(bpf_link__destroy(link))return 22;bpf_object__close(object);return 0;
}
