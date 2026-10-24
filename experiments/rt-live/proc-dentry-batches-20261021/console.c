// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"proc dentry case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 puts("case,checks,errors,live_status,dead_status_errno,dead_lookup_errno,dead_relative_errno,sysctl_unchanged");
 int sysdir=open("/proc/sys/kernel",O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(sysdir<0)return 1;
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;int ready[2],release[2];
  CHECK("create child lifetime channels",pipe2(ready,O_CLOEXEC)==0&&pipe2(release,O_CLOEXEC)==0);if(errors)return 2;
  pid_t child=fork();CHECK("create process with retained proc entries",child>=0);if(child<0)return 3;
  if(!child){char token=1;close(ready[0]);close(release[1]);if(write(ready[1],&token,1)!=1||read(release[0],&token,1)!=1)_exit(3);_exit(17);}
  CHECK("close opposite channel ends",close(ready[1])==0&&close(release[0])==0);
  char token=0;CHECK("child is alive with channels open",read(ready[0],&token,1)==1&&token==1&&kill(child,0)==0);if(errors)return 4;
  char path[96];snprintf(path,sizeof(path),"/proc/%d",child);
  int directory=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);CHECK("open live process directory",directory>=0);if(errors)return 5;
  struct stat original,repeated,held;CHECK("live pathname and descriptor share inode",fstat(directory,&original)==0&&stat(path,&repeated)==0&&original.st_ino==repeated.st_ino&&S_ISDIR(original.st_mode)&&original.st_uid==getuid());if(errors)return 6;
  ino_t process_inode=original.st_ino;
  int status=openat(directory,"status",O_RDONLY|O_CLOEXEC);CHECK("open live process status",status>=0);if(errors)return 6;
  struct {uint64_t before;char text[4096];uint64_t after;} buffer;
  memset(&buffer,0xa5,sizeof(buffer));ssize_t n=pread(status,buffer.text,sizeof(buffer.text),0);
  CHECK("live status read preserves output guards",n>5&&!memcmp(buffer.text,"Name:",5)&&buffer.before==UINT64_C(0xa5a5a5a5a5a5a5a5)&&buffer.after==UINT64_C(0xa5a5a5a5a5a5a5a5));
  CHECK("positional status read preserves offset",lseek(status,0,SEEK_CUR)==0);
  int first=openat(sysdir,"pid_max",O_RDONLY|O_CLOEXEC),second=open("/proc/sys/kernel/pid_max",O_RDONLY|O_CLOEXEC);
  CHECK("open sysctl through two lookup paths",first>=0&&second>=0);if(errors)return 7;
  char before[64]={0},after[64]={0};ssize_t before_count=pread(first,before,sizeof(before)-1,0);
  CHECK("sysctl aliases retain inode",fstat(first,&original)==0&&fstat(second,&repeated)==0&&original.st_ino==repeated.st_ino&&S_ISREG(original.st_mode));
  CHECK("sysctl reads agree across repeated lookup",before_count>1&&pread(second,after,sizeof(after)-1,0)==before_count&&!memcmp(before,after,before_count));if(errors)return 7;
  char *end=NULL;unsigned long limit=strtoul(before,&end,10);CHECK("sysctl retains a positive process limit",limit>0&&end&&*end=='\n');
  CHECK("release child without losing proc descriptors",write(release[1],&token,1)==1&&close(release[1])==0&&close(ready[0])==0);
  int code=0;CHECK("child exits with expected status",waitpid(child,&code,0)==child&&WIFEXITED(code)&&WEXITSTATUS(code)==17);
  errno=0;int rc=stat(path,&repeated),lookup_error=errno;CHECK("dead process pathname disappears",rc==-1&&lookup_error==ENOENT);
  CHECK("held proc directory retains inode and owner",fstat(directory,&held)==0&&S_ISDIR(held.st_mode)&&held.st_ino==process_inode&&held.st_uid==getuid());
  memset(&buffer,0xa5,sizeof(buffer));errno=0;n=pread(status,buffer.text,sizeof(buffer.text),0);int status_error=errno;
  unsigned char expected[sizeof(buffer)];memset(expected,0xa5,sizeof(expected));
  CHECK("held status refuses dead process without output",n==-1&&status_error==ESRCH&&!memcmp(&buffer,expected,sizeof(buffer)));
  errno=0;int missing=openat(directory,"status",O_RDONLY|O_CLOEXEC),relative_error=errno;
  CHECK("relative lookup through dead proc directory refuses",missing==-1&&relative_error==ESRCH);
  memset(after,0,sizeof(after));CHECK("sysctl state survives process removal",pread(first,after,sizeof(after)-1,0)==before_count&&!memcmp(before,after,before_count));
  CHECK("sysctl descriptor offsets remain zero",lseek(first,0,SEEK_CUR)==0&&lseek(second,0,SEEK_CUR)==0);
  CHECK("close held process and sysctl descriptors",close(status)==0&&close(directory)==0&&close(first)==0&&close(second)==0);
  printf("%u,%u,%u,1,%d,%d,%d,1\n",test,checks,errors,status_error,lookup_error,relative_error);if(errors)return 8;
 }
 return close(sysdir)?9:0;
}
