// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdatomic.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <unistd.h>
#include "../../../runtime/link/include/cooperative_views.h"
struct shared {pthread_barrier_t gate;unsigned personality;dev_t device;ino_t inode;_Atomic unsigned ready[2],stop,failure;_Atomic uint64_t iterations[2];uint64_t begin_ns[2];};
#define PROGRESS "/rt-task-state-progress"
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(2);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
struct argument {struct shared *shared;unsigned slot;};
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"shared task state slot %u case %u check %u errno %d\n",slot,index,checks,errno);atomic_store(&s->failure,1);_exit(1);}}while(0)
static int rendezvous(pthread_barrier_t *gate){int rc=pthread_barrier_wait(gate);return rc==0||rc==PTHREAD_BARRIER_SERIAL_THREAD;}
static int worker(void *opaque){
 struct argument *a=opaque;struct shared *s=a->shared;unsigned slot=a->slot,index=0,checks=0;int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;
 alarm(45);CHECK(setpgid(0,0)==0);CHECK(getpgrp()==getpid());
 struct rt_cooperative_views views={0};if(compiled){CHECK(rt_cooperative_open(&views,"/task-manager.o")==0);CHECK(rt_cooperative_begin(&views,slot)==0);}
 unsigned assigned=s->personality^(slot?0:UNAME26);CHECK(personality(assigned)==(int)s->personality);
 FILE *out=fopen(slot?"/output/group-1.csv":"/output/group-0.csv","w");if(!out)_exit(2);
 fputs("case,checks,errors,shared_mask,private_personality,shared_inode,held_unlinked_bytes\n",out);
 for(index=0;index<64;index++){
  checks=0;char path[96];snprintf(path,sizeof(path),"/tmp/rt-shared-state-%u",index);
  if(slot==0)CHECK(umask(077)==002);
  CHECK(rendezvous(&s->gate));
  if(slot==1)CHECK(umask(002)==077);
  CHECK(rendezvous(&s->gate));CHECK(umask(002)==002);
  CHECK(personality(0xffffffffUL)==(int)assigned);struct utsname identity={0};CHECK(uname(&identity)==0);CHECK((strncmp(identity.release,"2.6.",4)==0)==!!(assigned&UNAME26));
  CHECK(syscall(SYS_getuid)==getuid());CHECK(syscall(SYS_geteuid)==geteuid());
  int fd=-1;struct stat state={0};
  if(slot==0){fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0777);CHECK(fd>=0);CHECK(fstat(fd,&state)==0&&(state.st_mode&0777)==0775);s->device=state.st_dev;s->inode=state.st_ino;}
  CHECK(rendezvous(&s->gate));
  if(slot==1){fd=open(path,O_RDWR|O_CLOEXEC);CHECK(fd>=0);CHECK(fstat(fd,&state)==0&&state.st_dev==s->device&&state.st_ino==s->inode&&(state.st_mode&0777)==0775);unsigned char byte=index+1;CHECK(pwrite(fd,&byte,1,0)==1);}
  CHECK(rendezvous(&s->gate));unsigned char observed=0;CHECK(pread(fd,&observed,1,0)==1&&observed==index+1);CHECK(fstat(fd,&state)==0&&state.st_size==1);
  CHECK(rendezvous(&s->gate));if(slot==0)CHECK(unlink(path)==0);
  CHECK(rendezvous(&s->gate));CHECK(fstat(fd,&state)==0&&state.st_nlink==0&&state.st_size==1);CHECK(pread(fd,&observed,1,0)==1&&observed==index+1);CHECK(close(fd)==0);
  CHECK(rendezvous(&s->gate));fprintf(out,"%u,%u,0,1,1,1,1\n",index,checks);
 }
 s->begin_ns[slot]=now();atomic_store(&s->ready[slot],1);
 while(!atomic_load(&s->stop)){
  CHECK(umask(002)==002);CHECK(personality(0xffffffffUL)==(int)assigned);
  CHECK(syscall(SYS_getuid)==getuid());CHECK(syscall(SYS_geteuid)==geteuid());
  atomic_fetch_add(&s->iterations[slot],1);sched_yield();
 }
 uint64_t end_ns=now(),iterations=atomic_load(&s->iterations[slot]);
 FILE *live=fopen(slot?"/output/live-1.csv":"/output/live-0.csv","w");if(!live)_exit(2);
 fprintf(live,"slot,pid,pgrp,iterations,begin_ns,end_ns,errors\n%u,%d,%d,%llu,%llu,%llu,0\n",slot,getpid(),getpgrp(),(unsigned long long)iterations,(unsigned long long)s->begin_ns[slot],(unsigned long long)end_ns);if(fclose(live))_exit(2);
 CHECK(personality(s->personality)==(int)assigned);
 if(compiled){CHECK(rt_cooperative_finish(&views,0)==0);CHECK(rt_cooperative_close(&views)==0);}
 if(fclose(out))_exit(2);_exit(0);
}
static struct shared *progress(int writable){
 int fd=open(PROGRESS,writable?O_RDWR:O_RDONLY);if(fd<0)return MAP_FAILED;
 struct shared *s=mmap(NULL,4096,PROT_READ|(writable?PROT_WRITE:0),MAP_SHARED,fd,0);close(fd);return s;
}
static int getters(void){
 puts("case,checks,errors");for(unsigned i=0;i<64;i++){
  if(syscall(SYS_getuid)!=getuid()||syscall(SYS_geteuid)!=geteuid())return 1;
  printf("%u,2,0\n",i);
 }return 0;
}
int main(int argc,char **argv){
 if(argc==3&&!strcmp(argv[1],"--snapshot")){
  struct shared *s=progress(0);if(s==MAP_FAILED)return 2;
  if(!atomic_load(&s->ready[0])||!atomic_load(&s->ready[1])||atomic_load(&s->failure))return 2;
  puts("slot,iterations,read_ns");for(unsigned slot=0;slot<2;slot++)printf("%u,%llu,%llu\n",slot,(unsigned long long)atomic_load(&s->iterations[slot]),(unsigned long long)now());
  return munmap(s,4096)?2:0;
 }
 if(argc==2&&(!strcmp(argv[1],"--release")||!strcmp(argv[1],"--getters"))){
  if(getters())return 1;
  if(!strcmp(argv[1],"--release")){struct shared *s=progress(1);if(s==MAP_FAILED)return 2;atomic_store(&s->stop,1);if(munmap(s,4096))return 2;}
  return 0;
 }
 if(argc!=1)return 2;
 alarm(60);int fd=open(PROGRESS,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);if(fd<0||ftruncate(fd,4096))return 2;
 struct shared *s=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(s==MAP_FAILED||close(fd))return 2;
 int original=personality(0xffffffffUL);if(original<0)return 2;s->personality=original;mode_t previous=umask(002);
 pthread_barrierattr_t attributes;if(pthread_barrierattr_init(&attributes)||pthread_barrierattr_setpshared(&attributes,PTHREAD_PROCESS_SHARED)||pthread_barrier_init(&s->gate,&attributes,2)||pthread_barrierattr_destroy(&attributes))return 2;
 struct argument args[2];pid_t children[2];void *stacks[2];
 for(unsigned slot=0;slot<2;slot++){stacks[slot]=mmap(NULL,1<<20,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);if(stacks[slot]==MAP_FAILED)return 2;args[slot]=(struct argument){s,slot};children[slot]=clone(worker,(char*)stacks[slot]+(1<<20),CLONE_FS|SIGCHLD,&args[slot]);if(children[slot]<0)return 2;}
 while((!atomic_load(&s->ready[0])||!atomic_load(&s->ready[1]))&&!atomic_load(&s->failure))usleep(1000);
 unsigned errors=atomic_load(&s->failure);
 if(!errors){
  int ready=open("/output/ready-state",O_CREAT|O_WRONLY|O_CLOEXEC,0600);if(ready<0||close(ready))return 2;
  const char *text=getenv("RT_WORKLOAD_READY_FD");if(text){char *end;long descriptor=strtol(text,&end,10);int64_t pid=getpid();if(*end||descriptor<0||rt_view_write(descriptor,&pid,sizeof(pid))||close(descriptor))return 2;}
  while(!atomic_load(&s->stop)&&!atomic_load(&s->failure))usleep(1000);
  errors=atomic_load(&s->failure);
 }
 if(errors)for(unsigned slot=0;slot<2;slot++)kill(children[slot],SIGTERM);
 for(unsigned slot=0;slot<2;slot++){int status;if(waitpid(children[slot],&status,0)!=children[slot]||!WIFEXITED(status)||WEXITSTATUS(status))errors++;if(munmap(stacks[slot],1<<20))errors++;}
 if(umask(previous)!=002||personality(0xffffffffUL)!=original)errors++;
 if(pthread_barrier_destroy(&s->gate)||munmap(s,4096))errors++;
 puts("cases,groups,shared_filesystem_context,parent_state_preserved,errors");printf("64,2,1,1,%u\n",errors);return errors?1:0;
}
