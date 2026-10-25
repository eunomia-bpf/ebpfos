// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <limits.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "../../../runtime/link/include/cooperative_views.h"
#define REQUIRE(x) do { if (!(x)) { fprintf(stderr,"group query line=%d errno=%d\n",__LINE__,errno); _exit(2); } } while (0)
#define EXPECT(x) do { ++checks; REQUIRE(x); } while (0)
#define MAX_BLOCKS 32
#define POLICIES 5
#define VERSIONS 4
struct cell { uint64_t begin,end,sum; unsigned previous; };
struct worker { pid_t pid,pgrp; unsigned checks; uint64_t calls[VERSIONS]; struct cell cell[MAX_BLOCKS][POLICIES]; };
struct shared { pthread_barrier_t barrier; atomic_uint ready; atomic_uint_fast64_t release_ns; unsigned final[MAX_BLOCKS][POLICIES]; struct worker worker[2]; };
struct argument { struct shared *s; unsigned group,blocks,iterations; int compiled; };
static uint64_t now(void) { struct timespec t; REQUIRE(clock_gettime(CLOCK_MONOTONIC_RAW,&t)==0); return (uint64_t)t.tv_sec*1000000000+t.tv_nsec; }
static void meet(struct shared *s) { int rc=pthread_barrier_wait(&s->barrier); REQUIRE(!rc||rc==PTHREAD_BARRIER_SERIAL_THREAD); }
static long query(struct worker *w,unsigned version,int size,void *buffer) { ++w->calls[version]; return syscall(SYS_getgroups,size,buffer); }
static unsigned validate(struct worker *w,unsigned version) {
 unsigned checks=0; const unsigned sizes[]={0,1,2,3,4,5,8,16,31,64};
 long page=sysconf(_SC_PAGESIZE); REQUIRE(page>=4096); unsigned char *area=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); REQUIRE(area!=MAP_FAILED); REQUIRE(mprotect(area+page,page,PROT_NONE)==0);
 for(unsigned test=0;test<sizeof(sizes)/sizeof(*sizes);++test) {
  unsigned count=sizes[test]; gid_t ids[67],expected[64],out[67];
  for(unsigned i=0;i<count;++i) ids[i]=4000+(count-1-i)/2;
  for(unsigned i=0;i<count;++i) expected[i]=4000+i/2;
  EXPECT(setgroups(count,ids)==0); memset(out,0xa5,sizeof(out));
  EXPECT(query(w,version,0,NULL)==count); EXPECT(query(w,version,0,area+page)==count);
  errno=0; EXPECT(query(w,version,-1,out)==-1&&errno==EINVAL);
  if(count>1) { errno=0; EXPECT(query(w,version,count-1,out)==-1&&errno==EINVAL); }
  EXPECT(query(w,version,count+3,out)==count);
  EXPECT(!memcmp(out,expected,count*sizeof(gid_t)));
  for(unsigned i=count;i<67;++i) EXPECT(out[i]==(gid_t)0xa5a5a5a5);
  if(count) for(unsigned which=0;which<3;++which) {
   unsigned prefix=which==0?0:which==1?count/2:count-1;
   gid_t *cross=(void*)(area+page-prefix*sizeof(gid_t)); memset(area,0xa5,page);
   errno=0; EXPECT(query(w,version,count,cross)==-1&&errno==EFAULT);
   for(unsigned i=0;i<prefix;++i) EXPECT(cross[i]==expected[i]);
   EXPECT(*(area+page-prefix*sizeof(gid_t)-1)==0xa5);
  }
 }
 EXPECT(munmap(area,2*page)==0); return checks;
}
static int caller(void *opaque) {
 struct argument *a=opaque; struct shared *s=a->s; unsigned group=a->group,checks=0; struct worker *w=&s->worker[group];
 alarm(180); REQUIRE(setpgid(0,0)==0); cpu_set_t cpu; CPU_ZERO(&cpu); CPU_SET(group,&cpu); REQUIRE(sched_setaffinity(0,sizeof(cpu),&cpu)==0);
 struct rt_cooperative_views views={0}; if(a->compiled) REQUIRE(rt_cooperative_open(&views,"/task-manager.o")==0&&views.count==VERSIONS);
 while(!atomic_load_explicit(&s->ready,memory_order_acquire)) sched_yield();
 w->pid=getpid(); w->pgrp=getpgrp(); REQUIRE(w->pid==w->pgrp);
 /* Neither caller has replaced credentials: fork/CLONE_FS retains the
  * parent's immutable group_info in both credential records. */
 if(a->compiled) { REQUIRE(rt_cooperative_begin(&views,group+1)==0); REQUIRE(rt_cooperative_finish(&views,1)==0); }
 gid_t inherited[6]; const gid_t shared_ids[4]={7001,7001,7003,7004}; memset(inherited,0xa5,sizeof(inherited)); meet(s);
 EXPECT(query(w,group+1,0,NULL)==4); EXPECT(query(w,group+1,6,inherited)==4);
 EXPECT(!memcmp(inherited,shared_ids,sizeof(shared_ids)));
 EXPECT(inherited[4]==(gid_t)0xa5a5a5a5&&inherited[5]==(gid_t)0xa5a5a5a5); meet(s);
 for(unsigned version=0;version<VERSIONS;++version) {
  if(a->compiled) { REQUIRE(rt_cooperative_begin(&views,version)==0); REQUIRE(rt_cooperative_finish(&views,1)==0); }
  checks+=validate(w,version);
 }
 gid_t ids[4],out[6]; long page=sysconf(_SC_PAGESIZE);
 unsigned char *fault=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); REQUIRE(fault!=MAP_FAILED); REQUIRE(mprotect(fault+page,page,PROT_NONE)==0);
 REQUIRE(personality(group?0:8)!=-1); meet(s);
 for(unsigned block=0;block<a->blocks;++block) {
  unsigned count=3+((group+block)&1),base=5000+group*1000+block*10;
  for(unsigned i=0;i<count;++i) ids[i]=base+i/2;
  REQUIRE(setgroups(count,ids)==0); meet(s);
  for(unsigned order=0;order<POLICIES;++order) {
  unsigned policy=(((block&4)?POLICIES-1-order:order)+block)%POLICIES;
  unsigned version=policy==4?count-2:policy;
  if(a->compiled) { REQUIRE(rt_cooperative_begin(&views,version)==0); REQUIRE(rt_cooperative_finish(&views,1)==0); }
  memset(out,0xa5,sizeof(out));
  EXPECT(query(w,version,0,fault+page)==count);
  errno=0; EXPECT(query(w,version,count-1,out)==-1&&errno==EINVAL);
  for(unsigned i=0;i<6;++i) EXPECT(out[i]==(gid_t)0xa5a5a5a5);
  EXPECT(query(w,version,6,out)==count); EXPECT(!memcmp(out,ids,count*sizeof(gid_t)));
  for(unsigned i=count;i<6;++i) EXPECT(out[i]==(gid_t)0xa5a5a5a5);
  gid_t *cross=(void*)(fault+page-(count-1)*sizeof(gid_t)); memset(fault,0xa5,page);
  errno=0; EXPECT(query(w,version,count,cross)==-1&&errno==EFAULT);
  for(unsigned i=0;i<count-1;++i) EXPECT(cross[i]==ids[i]);
  EXPECT(*(fault+page-(count-1)*sizeof(gid_t)-1)==0xa5);
  unsigned initial=(block*15+policy*3)&511;
  meet(s); if(!group) umask(initial); meet(s);
  w->cell[block][policy].previous=umask((initial+group+1)&511); meet(s);
  if(!group) s->final[block][policy]=umask(0077); meet(s);
  unsigned first=s->worker[0].cell[block][policy].previous,second=s->worker[1].cell[block][policy].previous,final=s->final[block][policy];
  int zero=first==initial&&second==((initial+1)&511),one=second==initial&&first==((initial+2)&511);
  EXPECT(zero!=one); EXPECT(final==((initial+(zero?2:1))&511));
  EXPECT(personality(0xffffffffUL)==(group?0:8));
  char path[100]; snprintf(path,sizeof(path),"/output/group-file-%d-%u-%u",w->pid,block,policy);
  int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0777); EXPECT(fd>=0); struct stat st; EXPECT(fstat(fd,&st)==0&&(st.st_mode&0777)==0700); EXPECT(close(fd)==0);EXPECT(unlink(path)==0); meet(s);
  for(unsigned warm=0;warm<2000;++warm) REQUIRE(query(w,version,count,out)==count);
  meet(s); if(!group) atomic_store_explicit(&s->release_ns,now()+1000000,memory_order_release); meet(s);
  uint64_t release=atomic_load_explicit(&s->release_ns,memory_order_acquire); while(now()<release) { }
  uint64_t sum=0,begin=now();
  for(unsigned i=0;i<a->iterations;++i) sum+=syscall(SYS_getgroups,count,out);
  uint64_t end=now(); w->calls[version]+=a->iterations;
  w->cell[block][policy].begin=begin;w->cell[block][policy].end=end;w->cell[block][policy].sum=sum;
  EXPECT(sum==(uint64_t)count*a->iterations); EXPECT(!memcmp(out,ids,count*sizeof(gid_t)));
  for(unsigned i=count;i<6;++i) EXPECT(out[i]==(gid_t)0xa5a5a5a5);
  EXPECT(sched_getcpu()==(int)group); meet(s);
 }
 }
 REQUIRE(munmap(fault,2*page)==0);
 if(a->compiled) REQUIRE(rt_cooperative_close(&views)==0);
 w->checks=checks; _exit(0);
}
int main(int argc,char **argv) {
 unsigned blocks=argc>1?strtoul(argv[1],NULL,10):32,iterations=argc>2?strtoul(argv[2],NULL,10):200000;
 REQUIRE(blocks>0&&blocks<=MAX_BLOCKS&&iterations>0&&iterations<=1000000); alarm(190);
 struct shared *s=mmap(NULL,sizeof(*s),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0); REQUIRE(s!=MAP_FAILED); memset(s,0,sizeof(*s));
 pthread_barrierattr_t attr; REQUIRE(pthread_barrierattr_init(&attr)==0); REQUIRE(pthread_barrierattr_setpshared(&attr,PTHREAD_PROCESS_SHARED)==0); REQUIRE(pthread_barrier_init(&s->barrier,&attr,2)==0); REQUIRE(pthread_barrierattr_destroy(&attr)==0);
 const gid_t shared_ids[4]={7001,7001,7003,7004}; REQUIRE(setgroups(4,shared_ids)==0);
 int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL; pid_t children[2]; struct argument args[2]; void *stacks[2];
 for(unsigned g=0;g<2;++g) { stacks[g]=mmap(NULL,1<<20,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0); REQUIRE(stacks[g]!=MAP_FAILED); args[g]=(struct argument){s,g,blocks,iterations,compiled};children[g]=clone(caller,(char*)stacks[g]+(1<<20),CLONE_FS|SIGCHLD,&args[g]); REQUIRE(children[g]>0); }
 atomic_store_explicit(&s->ready,1,memory_order_release);
 for(unsigned g=0;g<2;++g) {int status;REQUIRE(waitpid(children[g],&status,0)==children[g]&&WIFEXITED(status)&&WEXITSTATUS(status)==0);}
 FILE *f=fopen("/output/group-measurements.csv","w"); REQUIRE(f);fprintf(f,"group,pid,pgrp,cpu,block,policy,version,begin_ns,end_ns,iterations,return_sum,mask_previous,mask_final,group_count,credential_epoch\n");
 FILE *counts=fopen("/output/group-queries.csv","w");REQUIRE(counts);fprintf(counts,"group,pid,version,queries\n");
 puts("group,blocks,policies,iterations,checks,shared_fs,shared_groups,private_groups,errors");
 for(unsigned g=0;g<2;++g) {
  struct worker *w=&s->worker[g]; for(unsigned b=0;b<blocks;++b) for(unsigned p=0;p<POLICIES;++p) {struct cell *c=&w->cell[b][p];REQUIRE(c->begin<c->end);fprintf(f,"%u,%d,%d,%u,%u,%u,%u,%llu,%llu,%u,%llu,%u,%u,%u,%u\n",g,w->pid,w->pgrp,g,b,p,p==4?(3+((g+b)&1))-2:p,(unsigned long long)c->begin,(unsigned long long)c->end,iterations,(unsigned long long)c->sum,c->previous,s->final[b][p],3+((g+b)&1),b);}
  for(unsigned v=0;v<VERSIONS;++v) fprintf(counts,"%u,%d,%u,%llu\n",g,w->pid,v,(unsigned long long)w->calls[v]);
  printf("%u,%u,5,%u,%u,1,1,1,0\n",g,blocks,iterations,w->checks);
 }
 REQUIRE(fclose(f)==0&&fclose(counts)==0);REQUIRE(pthread_barrier_destroy(&s->barrier)==0);REQUIRE(munmap(s,sizeof(*s))==0);return 0;
}
