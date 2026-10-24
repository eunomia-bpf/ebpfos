// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/utsname.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "../../../runtime/include/cooperative_views.h"
#define PROGRESS "/rt-directory-progress"
struct shared {pthread_barrier_t gate;pthread_mutex_t lock;unsigned personality;pid_t parent;dev_t device;ino_t inode;off_t saved,end;unsigned done;_Atomic unsigned ready[2],stop[2],reaped[2],failure;_Atomic uint64_t iterations[2];uint64_t begin_ns[2];};
struct entry {uint64_t inode;int64_t offset;unsigned short reclen;unsigned char type;char name[];};
struct scan {unsigned tasks,dots,errors;};
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"shared directory slot %u case %u check %u errno %d\n",slot,index,checks,errno);atomic_store(&s->failure,1);_exit(1);}}while(0)
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(2);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int rendezvous(pthread_barrier_t *gate){int rc=pthread_barrier_wait(gate);return rc==0||rc==PTHREAD_BARRIER_SERIAL_THREAD;}
static struct scan scan(int fd,pid_t parent){
 struct scan result={0};unsigned char bytes[64];
 for(unsigned round=0;round<64;round++){
  long n=syscall(SYS_getdents64,fd,bytes,sizeof(bytes));if(n<0){result.errors++;break;}if(!n)return result;
  for(long pos=0;pos<n;){
   struct entry *e=(void*)(bytes+pos);size_t prefix=offsetof(struct entry,name);
   if((size_t)(n-pos)<prefix+1||e->reclen<prefix+1||e->reclen>(size_t)(n-pos)||!memchr(e->name,0,e->reclen-prefix)){result.errors++;return result;}
   if(!strcmp(e->name,".")||!strcmp(e->name,".."))result.dots++;
   else{char *end;unsigned long id=strtoul(e->name,&end,10);if(*end||id!=(unsigned long)parent||result.tasks||e->type!=4)result.errors++;result.tasks++;}
   pos+=e->reclen;
  }
 }result.errors++;return result;
}
struct argument {struct shared *shared;unsigned slot;int fd;};
static void worker(struct shared *s,unsigned slot,int fd){
 unsigned index=0,checks=0;int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;
 alarm(45);CHECK(setpgid(0,0)==0);CHECK(getpgrp()==getpid());
 struct rt_cooperative_views views={0};if(compiled){CHECK(rt_cooperative_open(&views,"/task-manager.o")==0);CHECK(rt_cooperative_begin(&views,slot)==0);CHECK(rt_cooperative_retire(&views,0)==0);CHECK(rt_cooperative_retire(&views,1)==0);}
 unsigned assigned=s->personality^(slot?0:UNAME26);CHECK(personality(assigned)==(int)s->personality);
 FILE *out=fopen(slot?"/output/group-1.csv":"/output/group-0.csv","w");if(!out)_exit(2);
 fputs("case,checks,errors,shared_inode,shared_position,resume_cookie,duplicate_position,shared_mask,private_personality\n",out);
 for(index=0;index<64;index++){
  checks=0;if(slot==0)CHECK(umask(077)==002);struct stat st;CHECK(fstat(fd,&st)==0&&st.st_dev==s->device&&st.st_ino==s->inode&&S_ISDIR(st.st_mode));int alias=-1;
  if(slot==0){CHECK(lseek(fd,0,SEEK_SET)==0);unsigned char dots[64];CHECK(syscall(SYS_getdents64,fd,dots,sizeof(dots))==48);s->saved=lseek(fd,0,SEEK_CUR);CHECK(s->saved>0);}
  CHECK(rendezvous(&s->gate));
  if(slot==1){CHECK(umask(002)==077);CHECK(lseek(fd,0,SEEK_CUR)==s->saved);struct scan remaining=scan(fd,s->parent);CHECK(!remaining.errors&&remaining.tasks==1&&remaining.dots==0);s->end=lseek(fd,0,SEEK_CUR);CHECK(s->end>=s->saved);}
  CHECK(rendezvous(&s->gate));
  if(slot==0){CHECK(lseek(fd,0,SEEK_CUR)==s->end);CHECK(lseek(fd,s->saved,SEEK_SET)==s->saved);}
  CHECK(rendezvous(&s->gate));
  if(slot==1){struct scan resumed=scan(fd,s->parent);CHECK(!resumed.errors&&resumed.tasks==1&&resumed.dots==0);alias=dup(fd);CHECK(alias>=0);CHECK(lseek(alias,0,SEEK_SET)==0);}
  CHECK(rendezvous(&s->gate));
  if(slot==0){CHECK(lseek(fd,0,SEEK_CUR)==0);struct scan rewind=scan(fd,s->parent);CHECK(!rewind.errors&&rewind.tasks==1&&rewind.dots==2);}
  CHECK(rendezvous(&s->gate));
  if(slot==1){CHECK(lseek(fd,0,SEEK_CUR)==s->end);errno=0;CHECK(lseek(alias,-1,SEEK_SET)==-1&&errno==EINVAL);CHECK(lseek(fd,0,SEEK_CUR)==s->end);errno=0;CHECK(lseek(alias,0,314)==-1&&errno==EINVAL);CHECK(lseek(fd,0,SEEK_CUR)==s->end);CHECK(close(alias)==0);}
  CHECK(rendezvous(&s->gate));CHECK(umask(002)==002);CHECK(personality(0xffffffffUL)==(int)assigned);struct utsname identity={0};CHECK(uname(&identity)==0);CHECK((strncmp(identity.release,"2.6.",4)==0)==!!(assigned&UNAME26));CHECK(syscall(SYS_getuid)==getuid());CHECK(syscall(SYS_geteuid)==geteuid());CHECK(rendezvous(&s->gate));
  fprintf(out,"%u,%u,0,1,1,1,1,1,1\n",index,checks);
 }
 if(fclose(out))_exit(2);s->begin_ns[slot]=now();
 for(;;){
  if(atomic_load(&s->stop[slot]))break;
  CHECK(pthread_mutex_lock(&s->lock)==0);
  CHECK(lseek(fd,0,SEEK_SET)==0);struct scan complete=scan(fd,s->parent);CHECK(!complete.errors&&complete.tasks==1&&complete.dots==2);
  off_t end=lseek(fd,0,SEEK_CUR);CHECK(end>0);int alias=dup(fd);CHECK(alias>=0);CHECK(lseek(alias,0,SEEK_CUR)==end);CHECK(close(alias)==0);
  CHECK(umask(002)==002);CHECK(personality(0xffffffffUL)==(int)assigned);
  atomic_fetch_add(&s->iterations[slot],1);atomic_store(&s->ready[slot],1);
  CHECK(pthread_mutex_unlock(&s->lock)==0);
 }
 uint64_t end_ns=now(),iterations=atomic_load(&s->iterations[slot]);
 CHECK(personality(s->personality)==(int)assigned);
 if(compiled){CHECK(rt_cooperative_finish(&views,0)==0);CHECK(rt_cooperative_close(&views)==0);}
 CHECK(close(fd)==0);
 FILE *live=fopen(slot?"/output/live-1.csv":"/output/live-0.csv","w");if(!live)_exit(2);
 fprintf(live,"slot,pid,pgrp,iterations,begin_ns,end_ns,errors\n%u,%d,%d,%llu,%llu,%llu,0\n",slot,getpid(),getpgrp(),(unsigned long long)iterations,(unsigned long long)s->begin_ns[slot],(unsigned long long)end_ns);if(fclose(live))_exit(2);_exit(0);
}
static int start_worker(void *opaque){struct argument *a=opaque;worker(a->shared,a->slot,a->fd);return 1;}
static struct shared *progress(int writable){int fd=open(PROGRESS,writable?O_RDWR:O_RDONLY);if(fd<0)return MAP_FAILED;struct shared *s=mmap(NULL,4096,PROT_READ|(writable?PROT_WRITE:0),MAP_SHARED,fd,0);close(fd);return s;}
static int getters(void){puts("case,checks,errors");for(unsigned i=0;i<64;i++){if(syscall(SYS_getuid)!=getuid()||syscall(SYS_geteuid)!=geteuid())return 1;printf("%u,2,0\n",i);}return 0;}
int main(int argc,char **argv){
 if(argc==2&&!strcmp(argv[1],"--survivor-progress")){alarm(15);struct shared *s=progress(0);if(s==MAP_FAILED||!atomic_load(&s->reaped[0])||atomic_load(&s->stop[1]))return 2;uint64_t before=atomic_load(&s->iterations[1]);while(atomic_load(&s->iterations[1])<=before&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))return 2;puts("checks,errors\n3,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--stop-first")){alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;atomic_store(&s->stop[0],1);while(!atomic_load(&s->reaped[0])&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure)||!atomic_load(&s->iterations[1]))return 2;puts("slot,reaped,survivor_ready\n0,1,1");return munmap(s,4096)?2:0;}
 if(argc==3&&!strcmp(argv[1],"--snapshot")){struct shared *s=progress(0);if(s==MAP_FAILED)return 2;if(!atomic_load(&s->ready[0])||!atomic_load(&s->ready[1])||atomic_load(&s->failure))return 2;puts("slot,iterations,read_ns");for(unsigned slot=0;slot<2;slot++)printf("%u,%llu,%llu\n",slot,(unsigned long long)atomic_load(&s->iterations[slot]),(unsigned long long)now());return munmap(s,4096)?2:0;}
 if(argc==2&&(!strcmp(argv[1],"--release")||!strcmp(argv[1],"--getters"))){if(getters())return 1;if(!strcmp(argv[1],"--release")){struct shared *s=progress(1);if(s==MAP_FAILED)return 2;atomic_store(&s->stop[0],1);atomic_store(&s->stop[1],1);if(munmap(s,4096))return 2;}return 0;}
 if(argc!=1)return 2;
 alarm(60);int memory=open(PROGRESS,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);if(memory<0||ftruncate(memory,4096))return 2;struct shared *s=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,memory,0);if(s==MAP_FAILED||close(memory))return 2;s->parent=getpid();int original=personality(0xffffffffUL);if(original<0)return 2;s->personality=original;mode_t previous=umask(002);
 int fd=open("/proc/self/task",O_RDONLY|O_DIRECTORY|O_CLOEXEC);struct stat st;if(fd<0||fstat(fd,&st))return 2;s->device=st.st_dev;s->inode=st.st_ino;
 pthread_barrierattr_t attributes;if(pthread_barrierattr_init(&attributes)||pthread_barrierattr_setpshared(&attributes,PTHREAD_PROCESS_SHARED)||pthread_barrier_init(&s->gate,&attributes,2)||pthread_barrierattr_destroy(&attributes))return 2;
 pthread_mutexattr_t ma;if(pthread_mutexattr_init(&ma)||pthread_mutexattr_setpshared(&ma,PTHREAD_PROCESS_SHARED)||pthread_mutex_init(&s->lock,&ma)||pthread_mutexattr_destroy(&ma))return 2;
 struct rt_cooperative_views parent_views={0};int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;if(compiled&&rt_cooperative_open(&parent_views,"/task-manager.o"))return 2;
 pid_t children[2];void *stacks[2];struct argument args[2];
 for(unsigned slot=0;slot<2;slot++){stacks[slot]=mmap(NULL,1<<20,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);if(stacks[slot]==MAP_FAILED)return 2;args[slot]=(struct argument){s,slot,fd};children[slot]=clone(start_worker,(char*)stacks[slot]+(1<<20),CLONE_FS|SIGCHLD,&args[slot]);if(children[slot]<0)return 2;}
 if(compiled&&rt_cooperative_close(&parent_views))return 2;
 while((!atomic_load(&s->ready[0])||!atomic_load(&s->ready[1]))&&!atomic_load(&s->failure))usleep(1000);
 unsigned errors=atomic_load(&s->failure);
 if(!errors){int ready=open("/output/ready-state",O_CREAT|O_WRONLY|O_CLOEXEC,0600);if(ready<0||close(ready))return 2;const char *text=getenv("RT_WORKLOAD_READY_FD");if(text){char *end;long descriptor=strtol(text,&end,10);int64_t pid=getpid();if(*end||descriptor<0||rt_view_write(descriptor,&pid,sizeof(pid))||close(descriptor))return 2;}while((!atomic_load(&s->reaped[0])||!atomic_load(&s->reaped[1]))&&!atomic_load(&s->failure)){
   for(unsigned slot=0;slot<2;slot++)if(!atomic_load(&s->reaped[slot])){int status=0;pid_t result=waitpid(children[slot],&status,WNOHANG);if(result<0)return 2;if(result){if(!WIFEXITED(status)||WEXITSTATUS(status)){atomic_store(&s->failure,1);break;}atomic_store(&s->reaped[slot],1);}}
   usleep(1000);
  }errors=atomic_load(&s->failure);}
 if(errors)for(unsigned slot=0;slot<2;slot++)kill(children[slot],SIGTERM);
 for(unsigned slot=0;slot<2;slot++){int status;if(!atomic_load(&s->reaped[slot])&&(waitpid(children[slot],&status,0)!=children[slot]||!WIFEXITED(status)||WEXITSTATUS(status)))errors++;if(munmap(stacks[slot],1<<20))errors++;}
 if(umask(previous)!=002||personality(0xffffffffUL)!=original)errors++;
 if(close(fd)||pthread_mutex_destroy(&s->lock)||pthread_barrier_destroy(&s->gate)||munmap(s,4096))errors++;
 puts("cases,groups,shared_directory_description,resume_cookie_preserved,shared_filesystem_context,parent_state_preserved,errors");printf("64,2,1,1,1,1,%u\n",errors);return errors?1:0;
}
