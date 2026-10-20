// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/uio.h>
#include <sys/wait.h>
#include <unistd.h>
static uint64_t hash(const unsigned char *p,size_t size)
{uint64_t h=UINT64_C(14695981039346656037);for(size_t i=0;i<size;i++)h=(h^p[i])*UINT64_C(1099511628211);return h;}
static int transfer(unsigned char *mapped,int readable,uint64_t *value)
{
 int pipes[2];if(pipe2(pipes,O_CLOEXEC))return 1;
 struct iovec iov={.iov_base=mapped,.iov_len=4096};errno=0;
 ssize_t count=vmsplice(pipes[1],&iov,1,0);int error=errno,bad=0;
 if(readable){
  unsigned char data[4096];if(count!=4096||read(pipes[0],data,sizeof(data))!=sizeof(data))bad=2;
  else{*value=hash(data,sizeof(data));bad=*value!=hash(mapped,4096);}
 }else bad=count!=-1||error!=EFAULT;
 close(pipes[0]);close(pipes[1]);return bad;
}
static int check(unsigned index,int fd,int shared,unsigned offset)
{
 unsigned flags=shared?MAP_SHARED:MAP_PRIVATE;if(fd<0)flags|=MAP_ANONYMOUS;
 unsigned char *mapped=mmap(NULL,8192,PROT_READ|PROT_WRITE,flags,fd,offset);
 if(mapped==MAP_FAILED)return 1;
 for(unsigned i=0;i<8192;i++)mapped[i]=(unsigned char)(i*17+index);
 uint64_t expected=hash(mapped,4096),actual=0;
 if(transfer(mapped,1,&actual)||actual!=expected)return 2;
 if(mprotect(mapped,8192,PROT_NONE)||transfer(mapped,0,&actual))return 3;
 if(mprotect(mapped,8192,PROT_READ)||hash(mapped,4096)!=expected)return 4;
 pid_t child=fork();if(child<0)return 5;
 if(!child){signal(SIGSEGV,SIG_DFL);mapped[0]^=128;_exit(3);}
 int status=-1;if(waitpid(child,&status,0)!=child||!WIFSIGNALED(status)||WTERMSIG(status)!=SIGSEGV)return 6;
 if(mprotect(mapped,8192,PROT_READ|PROT_WRITE))return 7;
 mapped[0]^=128;if(transfer(mapped,1,&actual)||actual!=hash(mapped,4096))return 8;
 if(fd>=0){
  unsigned char file[8192];if(pread(fd,file,sizeof(file),offset)!=sizeof(file))return 9;
  if(shared&&memcmp(file,mapped,sizeof(file)))return 10;
  if(!shared&&file[0]!=0)return 11;
 }
 if(munmap(mapped,8192))return 12;
 printf("%u,%s,%u,%u,1,1,1,%llu\n",index,fd<0?"anonymous":"file",shared,offset,(unsigned long long)actual);
 return 0;
}
int main(void)
{
 struct rlimit zero={0,0};if(setrlimit(RLIMIT_CORE,&zero))return 10;
 int regular=open("/tmp/vma-data",O_CREAT|O_TRUNC|O_RDWR|O_CLOEXEC,0600);
 int memory=memfd_create("rt-vma",MFD_CLOEXEC);
 if(regular<0||memory<0)return 11;
 unsigned char clear[16384]={0};
 puts("index,backing,shared,offset,transfer,denied,write_fault,checksum");unsigned index=0;
 for(unsigned repeat=0;repeat<8;repeat++)for(unsigned type=0;type<3;type++)for(unsigned shared=0;shared<2;shared++){
  int fd=type==0?-1:type==1?regular:memory;
  for(unsigned page=0;page<(type?2U:1U);page++){
   if(fd>=0&&(ftruncate(fd,16384)||pwrite(fd,clear,sizeof(clear),0)!=sizeof(clear)))return 12;
   int error=check(index++,fd,shared,page*4096);
   if(error){fprintf(stderr,"VMA case %u type %u shared %u page %u error %d errno %d\n",index-1,type,shared,page,error,errno);return 13;}
  }
 }
 close(regular);close(memory);return unlink("/tmp/vma-data")?14:0;
}
