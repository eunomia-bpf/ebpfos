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
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"directory cookie case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
struct worker {_Atomic pid_t tid;_Atomic unsigned *stop;};
static void *worker(void *arg){struct worker *w=arg;atomic_store(&w->tid,syscall(SYS_gettid));while(!atomic_load(w->stop))sched_yield();return NULL;}
struct entry {uint64_t inode;int64_t offset;unsigned short reclen;unsigned char type;char name[];};
struct scan {unsigned tasks,dots,mask,errors;};
static struct scan scan(int fd,const pid_t *tids){
 struct scan result={0};unsigned char bytes[64];
 for(unsigned round=0;round<64;round++){
  long n=syscall(SYS_getdents64,fd,bytes,sizeof(bytes));if(n<0){result.errors++;break;}if(!n)return result;
  for(long pos=0;pos<n;){
   struct entry *e=(void*)(bytes+pos);size_t prefix=offsetof(struct entry,name);
   if((size_t)(n-pos)<prefix+1||e->reclen<prefix+1||e->reclen>(size_t)(n-pos)||!memchr(e->name,0,e->reclen-prefix)){result.errors++;return result;}
   if(!strcmp(e->name,".")||!strcmp(e->name,".."))result.dots++;
   else{char *end;unsigned long id=strtoul(e->name,&end,10);unsigned bit=0;for(unsigned i=0;i<3;i++)if(id==(unsigned long)tids[i])bit=1U<<i;if(*end||!bit||(result.mask&bit)||e->type!=4)result.errors++;result.mask|=bit;result.tasks++;}
   pos+=e->reclen;
  }
 }result.errors++;return result;
}
int main(void){
 alarm(60);unsigned index=0,checks=0;_Atomic unsigned stop=0;struct worker workers[2]={{.stop=&stop},{.stop=&stop}};pthread_t threads[2];
 CHECK(pthread_create(&threads[0],NULL,worker,&workers[0])==0);CHECK(pthread_create(&threads[1],NULL,worker,&workers[1])==0);
 while(!atomic_load(&workers[0].tid)||!atomic_load(&workers[1].tid))sched_yield();pid_t tids[3]={syscall(SYS_gettid),atomic_load(&workers[0].tid),atomic_load(&workers[1].tid)};
 puts("case,checks,errors,task_entries,resumed_entries,rewind_entries,shared_position");
 for(index=0;index<64;index++){
  checks=0;
  CHECK(tids[0]>0&&tids[1]>0&&tids[2]>0&&tids[0]!=tids[1]&&tids[0]!=tids[2]&&tids[1]!=tids[2]);
  int fd=open("/proc/self/task",O_RDONLY|O_DIRECTORY|O_CLOEXEC);CHECK(fd>=0);struct stat st;CHECK(fstat(fd,&st)==0&&S_ISDIR(st.st_mode));
  unsigned char initial[64];CHECK(syscall(SYS_getdents64,fd,initial,sizeof(initial))==48);
  off_t saved=lseek(fd,0,SEEK_CUR);CHECK(saved>0);CHECK(lseek(fd,0,SEEK_CUR)==saved);
  struct scan remaining=scan(fd,tids);CHECK(remaining.errors==0&&remaining.tasks==3&&remaining.mask==7&&remaining.dots==0);
  CHECK(lseek(fd,saved,SEEK_SET)==saved);struct scan resumed=scan(fd,tids);CHECK(resumed.errors==0&&resumed.tasks==3&&resumed.mask==7&&resumed.dots==0);
  off_t end=lseek(fd,0,SEEK_CUR);CHECK(end>=saved);errno=0;CHECK(lseek(fd,-1,SEEK_SET)==-1&&errno==EINVAL);CHECK(lseek(fd,0,SEEK_CUR)==end);
  errno=0;CHECK(lseek(fd,0,314)==-1&&errno==EINVAL);CHECK(lseek(fd,0,SEEK_CUR)==end);
  int alias=dup(fd);CHECK(alias>=0);CHECK(lseek(alias,0,SEEK_SET)==0);CHECK(lseek(fd,0,SEEK_CUR)==0);
  struct scan rewind=scan(fd,tids);CHECK(rewind.errors==0&&rewind.tasks==3&&rewind.mask==7&&rewind.dots==2);CHECK(lseek(alias,0,SEEK_CUR)==lseek(fd,0,SEEK_CUR));
  CHECK(close(fd)==0);CHECK(lseek(alias,saved,SEEK_SET)==saved);struct scan held=scan(alias,tids);CHECK(held.errors==0&&held.tasks==3&&held.mask==7&&held.dots==0);CHECK(close(alias)==0);
  printf("%u,%u,0,3,3,3,1\n",index,checks);
 }
 atomic_store(&stop,1);CHECK(pthread_join(threads[0],NULL)==0);CHECK(pthread_join(threads[1],NULL)==0);
 return 0;
}
