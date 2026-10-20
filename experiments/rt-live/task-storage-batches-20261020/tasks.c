// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
static int call(enum bpf_cmd command,union bpf_attr*a){return syscall(SYS_bpf,command,a,sizeof(*a));}
static int btf_fd(void)
{
 unsigned char blob[256]={0};uint32_t types[]={1,BTF_KIND_INT<<24,4,32,5,BTF_KIND_INT<<24,8,64};const char names[]="\0u32\0u64\0";char log[4096]={0};
 struct btf_header*h=(void*)blob;*h=(struct btf_header){.magic=BTF_MAGIC,.version=BTF_VERSION,.hdr_len=sizeof(*h),.type_len=sizeof(types),.str_off=sizeof(types),.str_len=sizeof(names)};
 memcpy(blob+sizeof(*h),types,sizeof(types));memcpy(blob+sizeof(*h)+sizeof(types),names,sizeof(names));
 union bpf_attr a;memset(&a,0,sizeof(a));a.btf=(uintptr_t)blob;a.btf_size=sizeof(*h)+sizeof(types)+sizeof(names);a.btf_log_buf=(uintptr_t)log;a.btf_log_size=sizeof(log);a.btf_log_level=1;
 int fd=call(BPF_BTF_LOAD,&a);if(fd<0)fprintf(stderr,"storage BTF errno %d %s\n",errno,log);return fd;
}
static int element(enum bpf_cmd command,int map,int key,uint64_t*value,unsigned flags)
{
 union bpf_attr a;memset(&a,0,sizeof(a));a.map_fd=map;a.key=(uintptr_t)&key;a.value=(uintptr_t)value;a.flags=flags;return call(command,&a);
}
static unsigned long long memory(int fd,unsigned width)
{
 char path[80],line[256];snprintf(path,sizeof(path),"/proc/self/fdinfo/%d",fd);FILE*f=fopen(path,"r");if(!f)return 0;unsigned seen=0,value;unsigned long long bytes=0;
 while(fgets(line,sizeof(line),f)){
  if(sscanf(line,"map_type: %u",&value)==1&&value==BPF_MAP_TYPE_TASK_STORAGE)seen|=1;
  if(sscanf(line,"key_size: %u",&value)==1&&value==4)seen|=2;
  if(sscanf(line,"value_size: %u",&value)==1&&value==width)seen|=4;
  if(sscanf(line,"max_entries: %u",&value)==1&&value==0)seen|=8;
  if(sscanf(line,"map_flags: %x",&value)==1&&value==BPF_F_NO_PREALLOC)seen|=16;
  if(sscanf(line,"memlock: %llu",&bytes)==1)seen|=32;
 }
 int failed=ferror(f);if(fclose(f)||failed||seen!=63)return 0;return bytes;
}
int main(void)
{
 int btf=btf_fd(),self=syscall(SYS_pidfd_open,getpid(),0);if(btf<0||self<0)return 10;
 puts("case,variant,value_size,errno,bucket_bytes,populated_bytes,duplicate_bytes,after_exit_bytes,self_retained,child_removed,dead_lookup_errno");
 for(unsigned i=0;i<64;i++){
  unsigned variant=i%8,width=i&1?4:8,key=4,entries=0,flags=BPF_F_NO_PREALLOC;int expected=0;
  if(variant==4){key=8;expected=EINVAL;}if(variant==5){entries=1;expected=EINVAL;}if(variant==6){flags=0;expected=EINVAL;}if(variant==7){width=1U<<20;expected=E2BIG;}
  union bpf_attr a;memset(&a,0,sizeof(a));a.map_type=BPF_MAP_TYPE_TASK_STORAGE;a.key_size=key;a.value_size=width;a.max_entries=entries;a.map_flags=flags;a.btf_fd=btf;a.btf_key_type_id=1;a.btf_value_type_id=width==4?1:2;
  errno=0;int fd=call(BPF_MAP_CREATE,&a),error=fd<0?errno:0;if(error!=expected){fprintf(stderr,"task-storage case %u errno %d expected %d\n",i,error,expected);return 11;}
  unsigned long long first=0,populated=0,duplicate_bytes=0,after=0;int retained=0,removed=0,dead_error=0;
  if(fd>=0){
   first=memory(fd,width);if(!first)return 12;uint64_t own=0x5000+i,other=0x6000+i,output=0;
   errno=0;if(element(BPF_MAP_LOOKUP_ELEM,fd,self,&output,0)!=-1||errno!=ENOENT)return 13;
   int release[2];if(pipe(release))return 14;pid_t child=fork();if(child<0)return 15;
   if(!child){close(release[1]);char byte=0;int n=read(release[0],&byte,1);close(release[0]);_exit(n==1&&byte=='g'?0:1);}
   close(release[0]);int pidfd=syscall(SYS_pidfd_open,child,0);if(pidfd<0)return 16;
   if(element(BPF_MAP_UPDATE_ELEM,fd,self,&own,BPF_NOEXIST)||element(BPF_MAP_UPDATE_ELEM,fd,pidfd,&other,BPF_NOEXIST))return 17;
   if(element(BPF_MAP_LOOKUP_ELEM,fd,self,&output,0)||output!=own)return 18;output=0;
   if(element(BPF_MAP_LOOKUP_ELEM,fd,pidfd,&output,0)||output!=other)return 19;
   uint64_t replacement=0x7000+i;errno=0;if(element(BPF_MAP_UPDATE_ELEM,fd,self,&replacement,BPF_NOEXIST)!=-1||errno!=EEXIST)return 20;
   output=0;if(element(BPF_MAP_LOOKUP_ELEM,fd,self,&output,0)||output!=own||element(BPF_MAP_UPDATE_ELEM,fd,self,&replacement,BPF_EXIST))return 21;
   populated=memory(fd,width);if(populated!=first)return 22;
   int duplicate=dup(fd);if(duplicate<0||close(fd))return 23;fd=duplicate;duplicate_bytes=memory(fd,width);if(duplicate_bytes!=first)return 24;
   if(!(variant&1)){if(element(BPF_MAP_DELETE_ELEM,fd,pidfd,0,0))return 25;errno=0;if(element(BPF_MAP_LOOKUP_ELEM,fd,pidfd,&output,0)!=-1||errno!=ENOENT)return 26;}
   char byte='g';if(write(release[1],&byte,1)!=1||close(release[1]))return 27;int status=-1;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 28;
   errno=0;if(element(BPF_MAP_LOOKUP_ELEM,fd,pidfd,&output,0)!=-1||errno!=ENOENT)return 29;dead_error=errno;removed=1;
   output=0;if(element(BPF_MAP_LOOKUP_ELEM,fd,self,&output,0)||output!=replacement)return 30;retained=1;
   after=memory(fd,width);if(after!=first||element(BPF_MAP_DELETE_ELEM,fd,self,0,0))return 31;
   errno=0;if(element(BPF_MAP_LOOKUP_ELEM,fd,self,&output,0)!=-1||errno!=ENOENT||close(pidfd)||close(fd))return 32;
  }
  printf("%u,%u,%u,%d,%llu,%llu,%llu,%llu,%d,%d,%d\n",i,variant,width,error,first,populated,duplicate_bytes,after,retained,removed,dead_error);
 }
 if(close(self)||close(btf))return 33;return 0;
}
