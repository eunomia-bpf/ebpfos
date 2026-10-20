// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/btf.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#define ROUNDS 32
struct shared { atomic_uint ready[2]; unsigned result[2][ROUNDS]; };
static int create(enum bpf_map_type type,unsigned key,unsigned value,unsigned entries,
                  unsigned flags,int inner,int btf,unsigned keytype,unsigned valuetype)
{
 LIBBPF_OPTS(bpf_map_create_opts,opts,.map_flags=flags,.inner_map_fd=inner,
             .btf_fd=btf,.btf_key_type_id=keytype,.btf_value_type_id=valuetype);
 return bpf_map_create(type,"rt_map_check",key,value,entries,&opts);
}
static int outcome(int fd,int expected)
{
 int error=fd<0?-errno:0;
 if(fd>=0)close(fd);
 if(error!=expected){fprintf(stderr,"creation error %d expected %d\n",error,expected);return 1;}
 return 0;
}
static int creation_checks(int template)
{
 struct btf *btf=btf__new_empty();if(libbpf_get_error(btf))return 1;
 int integer=btf__add_int(btf,"rt_u32",4,0),wide=btf__add_int(btf,"rt_u64",8,0);
 int structure=btf__add_struct(btf,"rt_key",4);
 if(integer<0||wide<0||structure<0||btf__add_field(btf,"key",integer,0,0)||btf__load_into_kernel(btf))return 2;
 int fd=btf__fd(btf);
 puts("section,index,accepted,rejected,state_checks");
 for(unsigned i=0;i<16;i++){
  if(outcome(create(BPF_MAP_TYPE_ARRAY,4,8,2,0,0,fd,integer,wide),0)||
     outcome(create(BPF_MAP_TYPE_ARRAY,4,8,2,0,0,fd,structure,wide),-EINVAL))return 3;
  if(outcome(create(BPF_MAP_TYPE_ARRAY_OF_MAPS,4,4,2,0,template,0,0,0),0)||
     outcome(create(BPF_MAP_TYPE_ARRAY_OF_MAPS,4,8,2,0,template,0,0,0),-EINVAL)||
     outcome(create(BPF_MAP_TYPE_ARRAY_OF_MAPS,8,4,2,0,template,0,0,0),-EINVAL)||
     outcome(create(BPF_MAP_TYPE_ARRAY_OF_MAPS,4,4,0,0,template,0,0,0),-EINVAL)||
     outcome(create(BPF_MAP_TYPE_ARRAY_OF_MAPS,4,4,2,BPF_F_RDONLY_PROG,template,0,0,0),-EINVAL)||
     outcome(create(BPF_MAP_TYPE_ARRAY_OF_MAPS,4,4,2,BPF_F_WRONLY_PROG,template,0,0,0),-EINVAL))return 4;
  printf("create,%u,2,6,0\n",i);
 }
 btf__free(btf);return 0;
}
static int wait_peer(struct shared *s,unsigned slot,unsigned round)
{
 for(unsigned i=0;i<10000000;i++){
  if(atomic_load_explicit(&s->ready[slot^1],memory_order_acquire)>=round)return 0;
  sched_yield();
 }
 return 1;
}
static int worker(struct shared *s,unsigned slot,int inner,int outer,const int bad[3],unsigned id)
{
 if(setpgid(0,0))return 20;
 for(unsigned r=0;r<ROUNDS;r++){
  for(unsigned b=0;b<3;b++){
   errno=0;
   if(!bpf_map_update_elem(outer,&slot,&bad[b],BPF_ANY)||errno!=EINVAL)return 21;
   unsigned retained=0;
   if(bpf_map_lookup_elem(outer,&slot,&retained)||retained!=id)return 22;
  }
  if(bpf_map_update_elem(outer,&slot,&inner,BPF_ANY))return 23;
  uint64_t value=(r+1)*100+slot;
  if(bpf_map_update_elem(inner,&slot,&value,BPF_ANY))return 24;
  atomic_store_explicit(&s->ready[slot],r*2+1,memory_order_release);
  if(wait_peer(s,slot,r*2+1))return 25;
  for(unsigned key=0;key<2;key++){
   uint64_t actual=0;
   if(bpf_map_lookup_elem(inner,&key,&actual)||actual!=(r+1)*100+key)return 26;
  }
  s->result[slot][r]=5;
  atomic_store_explicit(&s->ready[slot],r*2+2,memory_order_release);
  if(wait_peer(s,slot,r*2+2))return 27;
 }
 return 0;
}
int main(int argc,char **argv)
{
 if(argc!=2||strchr(argv[1],'/'))return 10;
 int inner=create(BPF_MAP_TYPE_HASH,4,8,2,0,0,0,0,0);
 int bad[]={create(BPF_MAP_TYPE_HASH,4,16,2,0,0,0,0,0),
            create(BPF_MAP_TYPE_ARRAY,4,8,2,0,0,0,0,0),
            create(BPF_MAP_TYPE_HASH,4,8,2,BPF_F_NO_PREALLOC,0,0,0,0)};
 if(inner<0||bad[0]<0||bad[1]<0||bad[2]<0)return 11;
 if(creation_checks(inner))return 12;
 int outer=create(BPF_MAP_TYPE_ARRAY_OF_MAPS,4,4,2,0,inner,0,0,0);
 struct bpf_map_info info={0};unsigned length=sizeof(info);
 if(outer<0||bpf_obj_get_info_by_fd(inner,&info,&length))return 13;
 for(unsigned slot=0;slot<2;slot++)if(bpf_map_update_elem(outer,&slot,&inner,BPF_ANY))return 14;
 struct shared *s=mmap(NULL,sizeof(*s),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
 if(s==MAP_FAILED)return 15;
 memset(s,0,sizeof(*s));atomic_init(&s->ready[0],0);atomic_init(&s->ready[1],0);
 pid_t children[2];
 for(unsigned slot=0;slot<2;slot++){
  children[slot]=fork();if(children[slot]<0)return 16;
  if(!children[slot])_exit(worker(s,slot,inner,outer,bad,info.id));
 }
 char path[160];snprintf(path,sizeof(path),"/output/map-processes-%s.csv",argv[1]);
 FILE *processes=fopen(path,"w");if(!processes)return 17;
 fprintf(processes,"slot,pid,pgrp\n");
 for(unsigned slot=0;slot<2;slot++){
  int status;if(waitpid(children[slot],&status,0)<0||!WIFEXITED(status)||WEXITSTATUS(status)){
   fprintf(stderr,"worker %u status %d\n",slot,status);return 18;
  }
  fprintf(processes,"%u,%d,%d\n",slot,children[slot],children[slot]);
  for(unsigned r=0;r<ROUNDS;r++){
   if(s->result[slot][r]!=5)return 19;
   printf("share-%u,%u,1,3,%u\n",slot,r,s->result[slot][r]);
  }
 }
 if(fclose(processes)||munmap(s,sizeof(*s)))return 30;
 close(outer);close(inner);for(unsigned i=0;i<3;i++)close(bad[i]);
 return 0;
}
