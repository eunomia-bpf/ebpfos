// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>
static int make(int btf,int key,int value)
{
 LIBBPF_OPTS(bpf_map_create_opts,opts,.map_flags=BPF_F_NO_PREALLOC,
             .btf_fd=btf,.btf_key_type_id=key,.btf_value_type_id=value);
 return bpf_map_create(BPF_MAP_TYPE_TASK_STORAGE,"rt_task_check",4,8,0,&opts);
}
int main(void)
{
 struct btf *btf=btf__new_empty();if(libbpf_get_error(btf))return 10;
 int integer=btf__add_int(btf,"rt_u32",4,0),wide=btf__add_int(btf,"rt_u64",8,0);
 int structure=btf__add_struct(btf,"rt_key",4);
 if(integer<0||wide<0||structure<0||btf__add_field(btf,"key",integer,0,0)||btf__load_into_kernel(btf))return 11;
 int pidfd=syscall(SYS_pidfd_open,getpid(),0);if(pidfd<0){perror("pidfd_open");return 12;}
 puts("index,rejected_key,duplicate_rejected,deleted,missing_rejected,value");
 for(unsigned i=0;i<32;i++){
  errno=0;int bad=make(btf__fd(btf),structure,wide);
  if(bad>=0||errno!=EINVAL){fprintf(stderr,"invalid key fd=%d errno=%d\n",bad,errno);return 13;}
  int map=make(btf__fd(btf),integer,wide);if(map<0){perror("task storage");return 14;}
  uint64_t value=1000+i,actual=0;
  if(bpf_map_update_elem(map,&pidfd,&value,BPF_NOEXIST)||bpf_map_lookup_elem(map,&pidfd,&actual)||actual!=value)return 15;
  errno=0;if(!bpf_map_update_elem(map,&pidfd,&value,BPF_NOEXIST)||errno!=EEXIST)return 16;
  if(bpf_map_delete_elem(map,&pidfd))return 17;
  errno=0;if(!bpf_map_lookup_elem(map,&pidfd,&actual)||errno!=ENOENT)return 18;
  printf("%u,1,1,1,1,%llu\n",i,(unsigned long long)value);close(map);
 }
 close(pidfd);btf__free(btf);return 0;
}
