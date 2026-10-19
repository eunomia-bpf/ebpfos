/* SPDX-License-Identifier: GPL-2.0-only */
/* Ordinary syscalls on one inherited memfd/open-file description. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sched.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
struct state {uint64_t magic,sequence,counts[2];};
static unsigned errors,checks;
static void check(int value){++checks;errors+=!value;}
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))exit(20);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void exact(int fd,void *data,size_t size,off_t at,int writing){
 ssize_t n=writing?pwrite(fd,data,size,at):pread(fd,data,size,at);
 if(n!=(ssize_t)size)exit(21);
}
static void wait_peer(unsigned group,const char *phase,const char *kind){
 char mine[160],peer[160];snprintf(mine,sizeof(mine),"/tmp/file-trial-%s-%s-%u",phase,kind,group);
 snprintf(peer,sizeof(peer),"/tmp/file-trial-%s-%s-%u",phase,kind,1-group);
 int fd=open(mine,O_CREAT|O_EXCL|O_WRONLY,0600);if(fd<0)exit(22);close(fd);
 for(unsigned i=0;i<30000;++i){if(!access(peer,F_OK))return;usleep(1000);}exit(23);
}
int main(int argc,char **argv){
 if(argc>=3&&!strcmp(argv[1],"launch")){
  int fd=memfd_create("rt-file-trial",0);if(fd<0||ftruncate(fd,65536)||dup2(fd,200)<0)return 24;
  if(fd!=200)close(fd);struct state s={0x727466696c657631ULL,0,{0,0}};exact(200,&s,sizeof(s),0,1);
  execvp(argv[2],argv+2);return 25;
 }
 if(argc!=6)return 2;
 unsigned group=strtoul(argv[1],0,10),stage=strtoul(argv[3],0,10),jobs=strtoul(argv[4],0,10);
 int fail=atoi(argv[5]);const char *phase=argv[2];if(group>1||!jobs||jobs>4096||stage>3)return 2;
 if(setpgid(0,0))return 34;
 int alias=dup(200);if(alias<0)return 26;
 struct stat identity;if(fstat(alias,&identity))return 27;
 char path[256];snprintf(path,sizeof(path),"/output/file-%u-%s-jobs.csv",group,phase);FILE *table=fopen(path,"w");if(!table)return 28;
 fprintf(table,"job,elapsed_ns,checks,errors,sequence\n");wait_peer(group,phase,"begin");uint64_t begin=now();
 for(unsigned i=0;i<jobs;++i){
  uint64_t first=now();unsigned before_checks=checks,before_errors=errors;
  while(mkdir("/tmp/file-trial-lock",0700)){if(errno!=EEXIST)return 29;sched_yield();}
  struct state s;exact(alias,&s,sizeof(s),0,0);
  check(s.magic==0x727466696c657631ULL);check(s.sequence==s.counts[0]+s.counts[1]);
  check(s.counts[group]==(uint64_t)stage*jobs+i);
  struct stat old,after;check(!fstat(alias,&old));
  off_t position=4096+group*8192,size=65536+(s.sequence%4)*4096;
  check(lseek(200,position,SEEK_SET)==position);check(lseek(alias,0,SEEK_CUR)==position);
  check(!syscall(SYS_ftruncate,alias,size));check(!fstat(200,&after));check(after.st_size==size);
  if(size>old.st_size){unsigned char zero=0xff;exact(200,&zero,1,size-1,0);check(zero==0);}
  unsigned char tail=0x30+group;exact(alias,&tail,1,size-1,1);
  check(!syscall(SYS_fallocate,200,FALLOC_FL_KEEP_SIZE,size+4096,4096));
  check(!fstat(alias,&after));check(after.st_size==size);
  unsigned char data[64],copy[64];memset(data,(i+stage*jobs+group)&255,sizeof(data));
  exact(alias,data,sizeof(data),position,1);exact(200,copy,sizeof(copy),position,0);check(!memcmp(data,copy,sizeof(data)));
  check(!syscall(SYS_fsync,alias));check(lseek(200,0,SEEK_CUR)==position);
  errno=0;check(syscall(SYS_ftruncate,200,(long)-1)==-1&&errno==EINVAL);
  errno=0;check(syscall(SYS_fallocate,alias,0,(long)-1,(long)4096)==-1&&errno==EINVAL);
  errno=0;check(syscall(SYS_fsync,-1)==-1&&errno==EBADF);
  ++s.sequence;++s.counts[group];exact(200,&s,sizeof(s),0,1);
  check(!fstat(200,&after));check(after.st_ino==identity.st_ino&&after.st_dev==identity.st_dev);
  if(rmdir("/tmp/file-trial-lock"))return 30;
  fprintf(table,"%u,%llu,%u,%u,%llu\n",i,(unsigned long long)(now()-first),checks-before_checks,errors-before_errors,(unsigned long long)s.sequence);
 }
 uint64_t end=now();if(fclose(table))return 31;wait_peer(group,phase,"done");
 struct state final;exact(alias,&final,sizeof(final),0,0);
 check(final.sequence==2ULL*(stage+1)*jobs);check(final.counts[0]==(uint64_t)(stage+1)*jobs);check(final.counts[1]==(uint64_t)(stage+1)*jobs);
 unsigned char final_data[64],expected[64];memset(expected,((stage+1)*jobs-1+group)&255,sizeof(expected));
 exact(200,final_data,sizeof(final_data),4096+group*8192,0);check(!memcmp(expected,final_data,sizeof(expected)));
 snprintf(path,sizeof(path),"/output/file-%u-%s-process.csv",group,phase);table=fopen(path,"w");if(!table)return 32;
 fprintf(table,"group,pid,pgrp,device,inode,jobs,checks,errors,sequence,own_count,begin_ns,end_ns\n%u,%d,%d,%llu,%llu,%u,%u,%u,%llu,%llu,%llu,%llu\n",group,getpid(),getpgrp(),(unsigned long long)identity.st_dev,(unsigned long long)identity.st_ino,jobs,checks,errors,(unsigned long long)final.sequence,(unsigned long long)final.counts[group],(unsigned long long)begin,(unsigned long long)end);
 fclose(table);close(alias);
 /* Interleaving can add one optional tail check. Compare invariant outcomes,
  * not the nondeterministic number of observed grow transitions. */
 printf("group,%u,phase,%s,requests,%u,sequence,%llu,own,%llu,errors,%u\n",group,phase,jobs,(unsigned long long)final.sequence,(unsigned long long)final.counts[group],errors);
 return errors?33:fail?7:0;
}
