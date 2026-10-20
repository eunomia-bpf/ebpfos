// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
static int make_map(void)
{
 struct btf *btf=btf__new_empty();if(libbpf_get_error(btf))return -1;
 int key=btf__add_int(btf,"rt_u32",4,0),word=btf__add_int(btf,"rt_u64",8,0);
 int data=btf__add_struct(btf,"rt_data",8);
 if(key<0||word<0||data<0||btf__add_field(btf,"word",word,0,0))return -1;
 int tag=btf__add_type_tag(btf,"uptr",data),pointer=btf__add_ptr(btf,tag);
 int value=btf__add_struct(btf,"rt_value",8);
 if(tag<0||pointer<0||value<0||btf__add_field(btf,"data",pointer,0,0)||btf__load_into_kernel(btf))return -1;
 LIBBPF_OPTS(bpf_map_create_opts,opts,.map_flags=BPF_F_NO_PREALLOC,.btf_fd=btf__fd(btf),
             .btf_key_type_id=key,.btf_value_type_id=value);
 int map=bpf_map_create(BPF_MAP_TYPE_TASK_STORAGE,"rt_uptr",4,8,0,&opts);
 btf__free(btf);return map;
}
int main(void)
{
 int map=make_map(),pidfd=syscall(SYS_pidfd_open,getpid(),0);
 int disk=open("/tmp/uptr-data",O_CREAT|O_TRUNC|O_RDWR|O_CLOEXEC,0600);
 int memory=memfd_create("rt-uptr",MFD_CLOEXEC);
 if(map<0||pidfd<0||disk<0||memory<0){perror("prepare uptr");return 10;}
 puts("index,backing,shared,mode,accepted,rejected,value");unsigned index=0;
 for(unsigned repeat=0;repeat<8;repeat++)for(unsigned type=0;type<5;type++)for(unsigned mode=0;mode<3;mode++){
  int fd=type==0?-1:type<3?disk:memory;unsigned shared=type==1||type==3;
  if(fd>=0&&(ftruncate(fd,0)||ftruncate(fd,4096)))return 11;
  int prot=mode==0?PROT_READ|PROT_WRITE:mode==1?PROT_READ:PROT_NONE;
  unsigned flags=shared?MAP_SHARED:MAP_PRIVATE;if(fd<0)flags|=MAP_ANONYMOUS;
  uint64_t *p=mmap(NULL,4096,prot,flags,fd,0);if(p==MAP_FAILED)return 12;
  uintptr_t pointer=(uintptr_t)p;errno=0;
  int result=bpf_map_update_elem(map,&pidfd,&pointer,BPF_NOEXIST),error=errno;
  uint64_t expected=0;
  if(mode==0){
   if(result){fprintf(stderr,"pin case %u: errno %d\n",index,error);return 13;}
   if(*p)return 14;expected=UINT64_C(10000)+index;*p=expected;
   if(bpf_map_delete_elem(map,&pidfd)||*p!=expected)return 15;
   if(fd>=0){uint64_t file=0;if(pread(fd,&file,8,0)!=8||file!=(shared?expected:0))return 16;}
  }else{
   if(result!=-EFAULT||error!=EFAULT){fprintf(stderr,"deny case %u result %d errno %d\n",index,result,error);return 17;}
   uintptr_t absent=0;errno=0;
   if(!bpf_map_lookup_elem(map,&pidfd,&absent)||errno!=ENOENT)return 18;
  }
  if(munmap(p,4096))return 19;
  printf("%u,%u,%u,%u,%u,%u,%llu\n",index++,type,shared,mode,mode==0,mode!=0,(unsigned long long)expected);
 }
 close(map);close(pidfd);close(disk);close(memory);return unlink("/tmp/uptr-data")?20:0;
}
