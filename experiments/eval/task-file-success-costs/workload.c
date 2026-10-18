// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static clockid_t measured_clock=CLOCK_MONOTONIC_RAW;
static const char *clock_name="CLOCK_MONOTONIC_RAW";
static uint64_t now(void) {
 struct timespec t;if(clock_gettime(measured_clock,&t))exit(80);
 return(uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static long operation(unsigned k,int fd,long size) {
 switch(k) {
 case 0:return syscall(SYS_fallocate,fd,0,0L,size);
 case 1:return syscall(SYS_fchown,fd,getuid(),getgid());
 case 2:return syscall(SYS_fdatasync,fd);
 case 3:return syscall(SYS_fsync,fd);
 case 4:return syscall(SYS_ftruncate,fd,size);
 default:return syscall(SYS_sync_file_range,fd,0L,size,0);
 }
}
static unsigned char value(unsigned record,unsigned i) {
 return(unsigned char)(record*31+i*17+(i>>7));
}
int main(int argc,char **argv) {
 if(argc!=3)return 1;
 const char *clock=getenv("RT_MEASURE_CLOCK");
 if(clock&&!strcmp(clock,"CLOCK_MONOTONIC")){measured_clock=CLOCK_MONOTONIC;clock_name=clock;}
 else if(clock&&strcmp(clock,"CLOCK_MONOTONIC_RAW"))return 1;
 char base[128],path[512];snprintf(base,sizeof(base),"/tmp/file-success-%ld",(long)getpid());
 if(mkdir(base,0700)||mount("tmpfs",base,"tmpfs",0,"size=8m"))return 2;
 snprintf(path,sizeof(path),"%s/records",base);
 int fd=open(path,O_RDWR|O_CREAT|O_EXCL,0600);if(fd<0)return 3;
 unsigned controls=0;
 for(unsigned k=0;k<6;k++) {
  if(operation(k,fd,4096)!=0)return 10+k;
  controls++;errno=0;if(operation(k,-1,4096)!=-1||errno!=EBADF)return 20+k;
  controls++;
 }
 unsigned records=0,calls=8192,bytes=0;uint64_t begin,end;
 unsigned char data[4096];
 if(!strcmp(argv[1],"records")) {
  records=64;calls=records*6;bytes=records*sizeof(data);
  if(ftruncate(fd,0))return 30;
  // This setup truncate is outside the timed window but enters the selected body.
  begin=now();
  for(unsigned r=0;r<records;r++) {
   long size=(long)(r+1)*sizeof(data);
   for(unsigned i=0;i<sizeof(data);i++)data[i]=value(r,i);
   if(operation(4,fd,size)||operation(0,fd,size)||operation(1,fd,size))return 31;
   if(pwrite(fd,data,sizeof(data),(off_t)r*sizeof(data))!=sizeof(data))return 32;
   if(operation(2,fd,size)||operation(3,fd,size)||operation(5,fd,size))return 33;
  }
  end=now();
  for(unsigned r=0;r<records;r++) {
   if(pread(fd,data,sizeof(data),(off_t)r*sizeof(data))!=sizeof(data))return 34;
   for(unsigned i=0;i<sizeof(data);i++)if(data[i]!=value(r,i))return 35;
  }
  struct stat st;if(fstat(fd,&st)||st.st_size!=bytes)return 36;
 } else if(!strcmp(argv[1],"fsync")) {
  begin=now();for(unsigned i=0;i<calls;i++)if(operation(3,fd,4096))return 37;end=now();
 } else return 38;
 if(close(fd)||unlink(path)||umount(base)||rmdir(base))return 39;
 if(snprintf(path,sizeof(path),"%s-file-success.csv",argv[2])>=(int)sizeof(path))return 40;
 FILE *out=fopen(path,"w");if(!out)return 41;
 fprintf(out,"workload,pid,controls,records_checked,bytes_checked,timed_calls,setup_truncate,begin_ns,end_ns,elapsed_ns,errors,filesystem,clock\n%s,%ld,%u,%u,%u,%u,%u,%llu,%llu,%llu,0,tmpfs,%s\n",argv[1],(long)getpid(),controls,records,bytes,calls,records?1:0,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),clock_name);
 return fclose(out)?42:0;
}
