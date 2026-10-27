// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "../scheduler-views/trace.h"
struct test_case {const char *fs,*options;unsigned mode,uid,gid;unsigned long blocks,files;int error;};
static const struct test_case cases[]={
 {"ramfs","mode=0701",0701,0,0,0,0,0},
 {"ramfs","mode=0750,unrecognized=1",0750,0,0,0,0,0},
 {"ramfs","mode=bogus",0,0,0,0,0,EINVAL},
 {"ramfs","unrecognized=1",0755,0,0,0,0,0},
 {"tmpfs","mode=0713,uid=17,gid=23,size=512k,nr_inodes=64",0713,17,23,128,64,0},
 {"tmpfs","mode=0724,size=256k,nr_inodes=32",0724,0,0,64,32,0},
 {"tmpfs","mode=bogus",0,0,0,0,0,EINVAL},
 {"tmpfs","unrecognized=1",0,0,0,0,0,EINVAL},
 {"tmpfs","size=bogus",0,0,0,0,0,EINVAL},
 {"tmpfs","mode=0700,noswap,size=128k,nr_inodes=16",0700,0,0,32,16,0},
};
static void require(int ok,const char *what)
{if(!ok){fprintf(stderr,"%s: errno=%d (%s)\n",what,errno,strerror(errno));exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *file=fopen("/proc/kallsyms","r");unsigned long long address;char kind,found[512];require(file!=NULL,"symbols");
 while(fscanf(file,"%llx %c %511s%*[^\n]\n",&address,&kind,found)==3)
  if(!strcmp(name,found)){fclose(file);require(address!=0,"symbol address");return address;}
 fclose(file);fprintf(stderr,"missing symbol %s\n",name);exit(1);
}
static void file_data(void)
{
 unsigned char input[64],output[64];for(unsigned i=0;i<sizeof(input);++i)input[i]=i+1;
 int fd=open("/tmp/rt-parameters/file",O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);require(fd>=0,"create file");
 require(pwrite(fd,input,sizeof(input),0)==sizeof(input),"write file");
 require(pread(fd,output,sizeof(output),0)==sizeof(output)&&!memcmp(input,output,sizeof(input)),"read file");
 require(!link("/tmp/rt-parameters/file","/tmp/rt-parameters/alias"),"hard link");
 struct stat first,second;require(!fstat(fd,&first)&&!stat("/tmp/rt-parameters/alias",&second)&&first.st_ino==second.st_ino&&first.st_nlink==2,"same linked inode");
 require(!unlink("/tmp/rt-parameters/alias")&&!unlink("/tmp/rt-parameters/file")&&!close(fd),"release file");
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")){
  if(!strcmp(argv[1],"pinned")){
   errno=0;long rc=syscall(SYS_delete_module,"rt_mount_versions",O_NONBLOCK);
   require(rc==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"linked provider retained");return 0;
  }
  for(unsigned i=0;i<5000;++i){if(!syscall(SYS_delete_module,"rt_mount_versions",O_NONBLOCK))return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);}
  require(0,"provider removal");
 }
 int tracing=!strcmp(argv[1],"trace"),trace=-1;if(!tracing&&strcmp(argv[1],"native"))return 2;
 unsigned long long arrays[]={symbol("__ebpfos_native_import_ramfs_fs_parameters"),symbol("__ebpfos_native_import_shmem_fs_parameters")};
 require(!mkdir("/tmp/rt-parameters",0700)||errno==EEXIST,"mount directory");
 if(tracing){trace=open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC);require(trace>=0&&!ioctl(trace,RT_SCHED_TRACE_START),"start trace");}
 puts("cpu,case,filesystem,attempts,mounted,rejected,error,mode,uid,gid,type,blocks,files,files_checked,bytes_checked,ramfs_array,shmem_array");
 for(unsigned cpu=0;cpu<4;++cpu){
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);require(!sched_setaffinity(0,sizeof(mask),&mask),"CPU affinity");
  for(unsigned c=0;c<sizeof(cases)/sizeof(cases[0]);++c){
   const struct test_case *test=&cases[c];unsigned mounted=0,rejected=0;struct stat st={};struct statfs fs={};
   for(unsigned i=0;i<8;++i){
    errno=0;int result=mount(test->fs,"/tmp/rt-parameters",test->fs,0,test->options),error=result?errno:0;
    require(error==test->error,"native mount result");
    if(error){++rejected;continue;}
    ++mounted;require(!stat("/tmp/rt-parameters",&st)&&!statfs("/tmp/rt-parameters",&fs),"mounted root");
    require(S_ISDIR(st.st_mode)&&(st.st_mode&07777)==test->mode&&st.st_uid==test->uid&&st.st_gid==test->gid,"parsed root attributes");
    require(fs.f_type==(!strcmp(test->fs,"tmpfs")?0x01021994:0x858458f6),"filesystem type");
    if(!strcmp(test->fs,"tmpfs"))require(fs.f_blocks==test->blocks&&fs.f_files==test->files,"parsed limits");
    file_data();require(!umount("/tmp/rt-parameters"),"unmount");
   }
   printf("%u,%u,%s,8,%u,%u,%d,%u,%u,%u,%llu,%llu,%llu,%u,%u,%llu,%llu\n",cpu,c,test->fs,mounted,rejected,test->error,(unsigned)(st.st_mode&07777),(unsigned)st.st_uid,(unsigned)st.st_gid,(unsigned long long)fs.f_type,(unsigned long long)fs.f_blocks,(unsigned long long)fs.f_files,mounted,mounted*64,arrays[0],arrays[1]);fflush(stdout);
  }
 }
 if(tracing){
  struct rt_sched_trace result={};require(!ioctl(trace,RT_SCHED_TRACE_READ,&result),"read trace");require(result.count==4,"trace methods");
  FILE *out=fopen("/output/trace.csv","w");require(out!=NULL,"trace output");fputs("method,cpu,calls,address\n",out);
  for(unsigned i=0;i<result.count;++i)for(unsigned cpu=0;cpu<4;++cpu)fprintf(out,"%u,%u,%llu,%llu\n",i,cpu,(unsigned long long)result.calls[i][cpu],(unsigned long long)result.address[i]);
  require(!fclose(out)&&!close(trace),"close trace");
 }
 return 0;
}
