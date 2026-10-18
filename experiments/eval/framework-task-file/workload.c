// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static uint64_t ns(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))exit(80);
 return(uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static int duplicate(int old,int dest,int flags) {return syscall(SYS_dup3,old,dest,flags);}
static int wait_ok(pid_t p) {int s;return waitpid(p,&s,0)==p&&WIFEXITED(s)&&WEXITSTATUS(s)==0;}
static unsigned char value(unsigned f,unsigned i) {return(unsigned char)(f*31+i*17+(i>>7));}
int main(int argc,char **argv) {
 if(argc!=3)return 1;
 char path[512],base[128],source[160],dest[160];
 snprintf(base,sizeof(base),"/tmp/file-work-%ld",(long)getpid());
 snprintf(source,sizeof(source),"%s/source",base);snprintf(dest,sizeof(dest),"%s/dest",base);
 if(mkdir(base,0700)||mkdir(source,0700)||mkdir(dest,0700))return 2;
 int original=open("/dev/null",O_RDWR);if(original<0)return 3;
 if(snprintf(path,sizeof(path),"%s-checks.csv",argv[2])>=(int)sizeof(path))return 4;
 FILE *checks=fopen(path,"w");if(!checks)return 5;
 fprintf(checks,"case,passed\n");int bad=0;
#define CHECK(label,expr) do{int pass=!!(expr);bad+=!pass;fprintf(checks,"%s,%d\n",label,pass);}while(0)
 CHECK("flags-zero",duplicate(original,203,0)==203&&fcntl(203,F_GETFD)==0);
 CHECK("cloexec",duplicate(original,203,O_CLOEXEC)==203&&fcntl(203,F_GETFD)==FD_CLOEXEC);
 errno=0;CHECK("invalid-flags",duplicate(original,203,1)==-1&&errno==EINVAL);
 errno=0;CHECK("same-fd",duplicate(original,original,0)==-1&&errno==EINVAL);
 errno=0;CHECK("bad-source",duplicate(-1,203,0)==-1&&errno==EBADF);
 errno=0;CHECK("bad-destination",duplicate(original,-1,0)==-1&&errno==EBADF);
 if(fclose(checks)||bad||close(203))return 6;
 unsigned units=1,files=0;uint64_t begin,end;
 if(!strcmp(argv[1],"tar")) {
  unsigned char data[4096];
  for(unsigned f=0;f<16;f++) {
   snprintf(path,sizeof(path),"%s/f%02u",source,f);int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);if(fd<0)return 7;
   for(unsigned i=0;i<sizeof(data);i++)data[i]=value(f,i);
   if(write(fd,data,sizeof(data))!=sizeof(data)||close(fd))return 8;
  }
  begin=ns();int channel[2];if(pipe(channel))return 9;
  if(duplicate(channel[1],203,0)!=203||duplicate(channel[0],204,O_CLOEXEC)!=204)return 10;
  close(channel[0]);close(channel[1]);
  pid_t writer=fork();if(writer<0)return 11;
  if(!writer) {if(dup2(203,STDOUT_FILENO)<0)_exit(81);close(203);close(204);execl("/bin/busybox","busybox","tar","-C",source,"-cf","-",".",(char*)0);_exit(82);}
  pid_t reader=fork();if(reader<0)return 12;
  if(!reader) {if(dup2(204,STDIN_FILENO)<0)_exit(83);close(203);close(204);execl("/bin/busybox","busybox","tar","-C",dest,"-xf","-",(char*)0);_exit(84);}
  close(203);close(204);if(!wait_ok(writer)||!wait_ok(reader))return 13;end=ns();
  for(unsigned f=0;f<16;f++) {
   snprintf(path,sizeof(path),"%s/f%02u",dest,f);int fd=open(path,O_RDONLY);if(fd<0)return 14;
   if(read(fd,data,sizeof(data))!=sizeof(data))return 15;
   for(unsigned i=0;i<sizeof(data);i++)if(data[i]!=value(f,i))return 16;
   unsigned char tail;if(read(fd,&tail,1)!=0||close(fd)||unlink(path))return 17;
   snprintf(path,sizeof(path),"%s/f%02u",source,f);if(unlink(path))return 18;files++;
  }
 } else if(!strcmp(argv[1],"pairs")) {
  units=8192;begin=ns();for(unsigned i=0;i<units;i++)if(duplicate(original,203,i&1?O_CLOEXEC:0)!=203)return 19;
  end=ns();if(close(203))return 20;
 } else return 21;
 if(close(original)||rmdir(source)||rmdir(dest)||rmdir(base))return 22;
 if(snprintf(path,sizeof(path),"%s-workload.csv",argv[2])>=(int)sizeof(path))return 23;
 FILE *out=fopen(path,"w");if(!out)return 24;
 fprintf(out,"workload,pid,units,files_checked,bytes_checked,begin_ns,end_ns,elapsed_ns,errors,clock\n%s,%ld,%u,%u,%u,%llu,%llu,%llu,0,CLOCK_MONOTONIC_RAW\n",argv[1],(long)getpid(),units,files,files*4096,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin));
 return fclose(out)?25:0;
}
