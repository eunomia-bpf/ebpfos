// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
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
#include "../../../runtime/include/cooperative_views.h"
struct shared {pthread_barrier_t gate;unsigned personality;dev_t device;ino_t inode;};
struct argument {struct shared *shared;unsigned slot;};
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"shared task state slot %u case %u check %u errno %d\n",slot,index,checks,errno);_exit(1);}}while(0)
static int rendezvous(pthread_barrier_t *gate){int rc=pthread_barrier_wait(gate);return rc==0||rc==PTHREAD_BARRIER_SERIAL_THREAD;}
static int worker(void *opaque){
 struct argument *a=opaque;struct shared *s=a->shared;unsigned slot=a->slot,index=0,checks=0;int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;
 alarm(30);CHECK(setpgid(0,0)==0);CHECK(getpgrp()==getpid());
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
 CHECK(personality(s->personality)==(int)assigned);
 if(compiled){CHECK(rt_cooperative_finish(&views,0)==0);CHECK(rt_cooperative_close(&views)==0);}
 if(fclose(out))_exit(2);_exit(0);
}
int main(void){
 struct shared *s=mmap(NULL,sizeof(*s),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(s==MAP_FAILED)return 2;
 int original=personality(0xffffffffUL);if(original<0)return 2;s->personality=original;mode_t previous=umask(002);
 pthread_barrierattr_t attributes;if(pthread_barrierattr_init(&attributes)||pthread_barrierattr_setpshared(&attributes,PTHREAD_PROCESS_SHARED)||pthread_barrier_init(&s->gate,&attributes,2)||pthread_barrierattr_destroy(&attributes))return 2;
 struct argument args[2];pid_t children[2];void *stacks[2];
 for(unsigned slot=0;slot<2;slot++){stacks[slot]=mmap(NULL,1<<20,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);if(stacks[slot]==MAP_FAILED)return 2;args[slot]=(struct argument){s,slot};children[slot]=clone(worker,(char*)stacks[slot]+(1<<20),CLONE_FS|SIGCHLD,&args[slot]);if(children[slot]<0)return 2;}
 unsigned errors=0;for(unsigned slot=0;slot<2;slot++){int status;if(waitpid(children[slot],&status,0)!=children[slot]||!WIFEXITED(status)||WEXITSTATUS(status))errors++;if(munmap(stacks[slot],1<<20))errors++;}
 if(umask(previous)!=002||personality(0xffffffffUL)!=original)errors++;
 if(pthread_barrier_destroy(&s->gate)||munmap(s,sizeof(*s)))errors++;
 puts("cases,groups,shared_filesystem_context,parent_state_preserved,errors");printf("64,2,1,1,%u\n",errors);return errors?1:0;
}
