// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
static int call(enum bpf_cmd op,union bpf_attr*a){return syscall(SYS_bpf,op,a,sizeof(*a));}
static int create(unsigned type,unsigned key,unsigned value,unsigned entries,unsigned flags)
{union bpf_attr a={.map_type=type,.key_size=key,.value_size=value,.max_entries=entries,.map_flags=flags};return call(BPF_MAP_CREATE,&a);}
static int update(int fd,void*value)
{unsigned key=0;union bpf_attr a={.map_fd=fd,.key=(uintptr_t)&key,.value=(uintptr_t)value};return call(BPF_MAP_UPDATE_ELEM,&a);}
static int lookup(int fd,void*value)
{unsigned key=0;union bpf_attr a={.map_fd=fd,.key=(uintptr_t)&key,.value=(uintptr_t)value};return call(BPF_MAP_LOOKUP_ELEM,&a);}
int main(void)
{
 long cpus=sysconf(_SC_NPROCESSORS_CONF);if(cpus<1||cpus>256)return 1;
 puts("case,type,key,value,entries,flags,errno,roundtrip,fd_mode,read_errno,write_errno");
 for(unsigned i=0;i<256;i++){
  unsigned type=i%2?BPF_MAP_TYPE_PERCPU_ARRAY:BPF_MAP_TYPE_ARRAY,key=4,value=8,entries=4,flags=0,variant=(i/2)%8;int expected=0;
  if(variant==1){key=0;expected=EINVAL;}
  if(variant==2){value=0;expected=EINVAL;}
  if(variant==3){entries=0;expected=EINVAL;}
  if(variant==4){value=0x80000000U;expected=E2BIG;}
  if(variant==5){flags=1U<<31;expected=EINVAL;}
  if(variant==6){flags=BPF_F_RDONLY|BPF_F_WRONLY;expected=EINVAL;}
  if(variant==7){flags=BPF_F_MMAPABLE;if(type==BPF_MAP_TYPE_PERCPU_ARRAY)expected=EINVAL;}
  errno=0;int fd=create(type,key,value,entries,flags),error=fd<0?errno:0,roundtrip=0;
  if(error!=expected){fprintf(stderr,"create %u fd %d errno %d expected %d\n",i,fd,error,expected);return 2;}
  if(fd>=0){
   uint64_t input[256],output[256]={0};for(unsigned c=0;c<256;c++)input[c]=1000+i;
   if(update(fd,input)||lookup(fd,output))return 3;
   for(long c=0;c<(type==BPF_MAP_TYPE_ARRAY?1:cpus);c++)if(output[c]!=input[c])return 4;
   if(close(fd))return 5;roundtrip=1;
  }
  printf("%u,%u,%u,%u,%u,%u,%d,%d,-1,-1,-1\n",i,type,key,value,entries,flags,error,roundtrip);
 }
 if(mkdir("/bpffs",0700)&&errno!=EEXIST)return 6;
 if(mount("bpf","/bpffs","bpf",0,0)&&errno!=EBUSY)return 7;
 int original=create(BPF_MAP_TYPE_ARRAY,4,8,4,0);if(original<0)return 8;
 static const char path[]="/bpffs/rt-map";union bpf_attr a={.bpf_fd=original,.pathname=(uintptr_t)path};
 if(call(BPF_OBJ_PIN,&a))return 9;uint64_t state=42;if(update(original,&state))return 10;
 for(unsigned i=0;i<64;i++){
  unsigned flags[]={0,BPF_F_RDONLY,BPF_F_WRONLY,BPF_F_RDONLY|BPF_F_WRONLY};unsigned access=flags[i%4];
  a=(union bpf_attr){.pathname=(uintptr_t)path,.file_flags=access};errno=0;int fd=call(BPF_OBJ_GET,&a),error=fd<0?errno:0;
  int mode=-1,read_error=-1,write_error=-1,roundtrip=0;
  if(i%4==3){if(fd!=-1||error!=EINVAL)return 11;}
  else{
   if(fd<0)return 12;mode=fcntl(fd,F_GETFL)&O_ACCMODE;
   if(mode!=(i%4==0?O_RDWR:i%4==1?O_RDONLY:O_WRONLY))return 13;
   uint64_t result=0,written=2000+i;errno=0;int got=lookup(fd,&result);read_error=got<0?errno:0;
   if(read_error!=(i%4==2?EPERM:0)||(!read_error&&result!=state))return 14;
   errno=0;int put=update(fd,&written);write_error=put<0?errno:0;
   if(write_error!=(i%4==1?EPERM:0))return 15;
   if(!write_error)state=written;
   if(lookup(original,&result)||result!=state||close(fd))return 16;roundtrip=1;
  }
  printf("%u,%u,4,8,4,%u,%d,%d,%d,%d,%d\n",256+i,BPF_MAP_TYPE_ARRAY,access,error,roundtrip,mode,read_error,write_error);
 }
 if(unlink(path)||close(original))return 17;return 0;
}
