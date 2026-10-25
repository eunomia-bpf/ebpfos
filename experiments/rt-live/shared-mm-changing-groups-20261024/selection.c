// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <limits.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/syscall.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#include "../../../runtime/link/include/cooperative_views.h"
#define REQUIRE(x) do { if(!(x)){fprintf(stderr,"selection line=%d errno=%d\n",__LINE__,errno);_exit(2);} } while(0)
#define EXPECT(x) do { ++v->checks;REQUIRE(x); } while(0)
enum { ROUNDS=64, PHASES=3, CAPACITY=20 };
struct sample { pid_t pid,tid,pgrp,parent,peer_tid;unsigned group,rounds,checks,group_queries,personality_calls,umask_calls,group_sets,file_checks,phase_queries[PHASES]; };
struct shared { pthread_barrier_t barrier;struct sample samples[2];struct bpf_object *manager;int compiled,views[2];void *bad[2],*stack;unsigned previous[2],final;pid_t peer_tid; };
static void meet(struct shared *s){int rc=pthread_barrier_wait(&s->barrier);REQUIRE(!rc||rc==PTHREAD_BARRIER_SERIAL_THREAD);}
static void bind_cpu(unsigned cpu){cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);REQUIRE(sched_setaffinity(0,sizeof(set),&set)==0);}
static void setup(struct shared *s,unsigned group){
 struct sample *v=&s->samples[group];v->group=group;v->pid=getpid();v->tid=syscall(SYS_gettid);v->pgrp=getpgrp();REQUIRE(v->pid==v->tid&&v->pid==v->pgrp);gid_t ids[4];unsigned count=3+group;for(unsigned i=0;i<count;++i)ids[i]=5000+100*group+i/2;REQUIRE(syscall(SYS_setgroups,count,ids)==0&&syscall(SYS_personality,group?0:8)!=-1);v->personality_calls=1;bind_cpu(group);
}
static void queries(struct shared *s,unsigned group,unsigned phase,unsigned round){
 struct sample *v=&s->samples[group];unsigned initial=((phase*ROUNDS+round)*3+31)&511;
 static const unsigned sizes[]={0,1,2,3,4,5,8,16};unsigned count=sizes[(phase*ROUNDS+round+group)%8];gid_t ids[16],out[CAPACITY];
 for(unsigned i=0;i<count;++i)ids[i]=5000+100*group+phase*20+i/2;
 ++v->group_sets;EXPECT(syscall(SYS_setgroups,count,ids)==0);
 if(group){++v->umask_calls;syscall(SYS_umask,initial);}meet(s);
 ++v->umask_calls;s->previous[group]=syscall(SYS_umask,(initial+group+1)&511);meet(s);
 unsigned chosen=(phase*43+round*11)&0777;
 if(group){++v->umask_calls;s->final=syscall(SYS_umask,chosen);}meet(s);
 int child_first=s->previous[0]==initial&&s->previous[1]==((initial+1)&511),parent_first=s->previous[1]==initial&&s->previous[0]==((initial+2)&511);EXPECT(child_first!=parent_first);EXPECT(s->final==((initial+(child_first?2:1))&511));
 char name[96];snprintf(name,sizeof(name),"/output/shared-mask-%u",group);int fd=open(name,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0666);EXPECT(fd>=0);struct stat st;EXPECT(fstat(fd,&st)==0);EXPECT((st.st_mode&0777)==(0666&~chosen));EXPECT(close(fd)==0&&unlink(name)==0);++v->file_checks;meet(s);
 const gid_t poison=0xa5a5a5a5U;memset(out,0xa5,sizeof(out));++v->group_queries;EXPECT(syscall(SYS_getgroups,CAPACITY,out)==count);for(unsigned i=0;i<CAPACITY;++i)EXPECT(out[i]==(i<count?ids[i]:poison));
 ++v->group_queries;EXPECT(syscall(SYS_getgroups,0,s->bad[group])==count);
 for(unsigned invalid=0;invalid<2;++invalid){memset(out,0xa5,sizeof(out));++v->group_queries;errno=0;EXPECT(syscall(SYS_getgroups,invalid?-1:count>1?(int)count-1:-2,out)==-1&&errno==EINVAL);for(unsigned i=0;i<CAPACITY;++i)EXPECT(out[i]==poison);}
 ++v->group_queries;errno=0;long result=syscall(SYS_getgroups,CAPACITY,s->bad[group]);EXPECT(count?(result==-1&&errno==EFAULT):result==0);
 gid_t *tail=(gid_t*)((char*)s->bad[group]-sizeof(gid_t));tail[-1]=tail[0]=poison;++v->group_queries;errno=0;result=syscall(SYS_getgroups,CAPACITY,tail);EXPECT(count>1?(result==-1&&errno==EFAULT):result==(long)count);EXPECT(tail[0]==(count?ids[0]:poison));EXPECT(tail[-1]==poison);
 ++v->personality_calls;EXPECT(syscall(SYS_personality,0xffffffffUL)==(group?0:8));v->phase_queries[phase]+=6;++v->rounds;meet(s);
}
static int child(void *opaque){
 struct shared *s=opaque;REQUIRE(setpgid(0,0)==0);struct rt_task_view_owner owner=RT_TASK_VIEW_OWNER_INITIALIZER;
 if(s->compiled)REQUIRE(rt_task_view_owner_init(&owner,s->manager)==0&&rt_task_view_owner_choose(&owner,s->manager,s->views[0])==0);
 setup(s,0);s->samples[0].parent=s->samples[1].pid;s->samples[0].peer_tid=s->peer_tid;
 for(unsigned phase=0;phase<PHASES;++phase){
  if(s->compiled&&phase==1)REQUIRE(rt_task_view_trial_begin(&owner,s->manager,s->views[1])==0);
  if(s->compiled&&phase==2)REQUIRE(rt_task_view_trial_finish(&owner,s->manager,0)==0);
  meet(s);for(unsigned round=0;round<ROUNDS;++round)queries(s,0,phase,round);meet(s);
 }
 if(s->compiled)REQUIRE(rt_task_view_owner_close(&owner,s->manager)==0);return 0;
}
static void *peer(void *opaque){
 struct shared *s=opaque;s->peer_tid=syscall(SYS_gettid);pid_t pid=clone(child,(char*)s->stack+128*1024,CLONE_VM|CLONE_FS|CLONE_FILES|SIGCHLD,s);REQUIRE(pid>0);int status;pid_t waited;do{waited=waitpid(pid,&status,0);}while(waited<0&&errno==EINTR);REQUIRE(waited==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0&&s->samples[0].pid==pid);return NULL;
}
int main(void){
 alarm(180);REQUIRE(setpgid(0,0)==0);struct shared state={0};const char *offered=getenv("RT_WORKLOAD_VIEW_FDS");state.compiled=offered!=NULL;
 if(offered){char *end;long one=strtol(offered,&end,10);REQUIRE(*end==','&&one>=0&&one<=INT_MAX);long two=strtol(end+1,&end,10);REQUIRE(!*end&&two>=0&&two<=INT_MAX);state.views[0]=one;state.views[1]=two;REQUIRE(rt_cooperative_load_manager("/task-manager.o",&state.manager)==0);}
 long page=sysconf(_SC_PAGESIZE);for(unsigned g=0;g<2;++g){void *area=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(area!=MAP_FAILED);state.bad[g]=(char*)area+page;REQUIRE(mprotect(state.bad[g],page,PROT_NONE)==0);}state.stack=mmap(NULL,128*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(state.stack!=MAP_FAILED);
 pthread_barrierattr_t attr;REQUIRE(pthread_barrierattr_init(&attr)==0&&pthread_barrierattr_setpshared(&attr,PTHREAD_PROCESS_SHARED)==0&&pthread_barrier_init(&state.barrier,&attr,2)==0&&pthread_barrierattr_destroy(&attr)==0);setup(&state,1);state.samples[1].parent=getpid();pthread_t worker;REQUIRE(pthread_create(&worker,NULL,peer,&state)==0);
 for(unsigned phase=0;phase<PHASES;++phase){meet(&state);for(unsigned round=0;round<ROUNDS;++round)queries(&state,1,phase,round);meet(&state);}void *returned;REQUIRE(pthread_join(worker,&returned)==0&&!returned&&pthread_barrier_destroy(&state.barrier)==0);state.samples[1].peer_tid=state.peer_tid;
 FILE *details=fopen("/output/shared-selection-details.csv","w");REQUIRE(details);fprintf(details,"pid,tid,pgrp,parent,peer_tid,group,rounds,checks,group_queries,personality_calls,umask_calls,clone_flags,errors,group_sets,file_checks,phase0_queries,phase1_queries,phase2_queries\n");for(int g=1;g>=0;--g){struct sample *v=&state.samples[g];REQUIRE(v->rounds==PHASES*ROUNDS&&v->group_queries==6*PHASES*ROUNDS&&v->personality_calls==1+PHASES*ROUNDS&&v->umask_calls==(g?3:1)*PHASES*ROUNDS&&v->group_sets==PHASES*ROUNDS&&v->file_checks==PHASES*ROUNDS);fprintf(details,"%d,%d,%d,%d,%d,%u,%u,%u,%u,%u,%u,1809,0,%u,%u,%u,%u,%u\n",v->pid,v->tid,v->pgrp,v->parent,v->peer_tid,v->group,v->rounds,v->checks,v->group_queries,v->personality_calls,v->umask_calls,v->group_sets,v->file_checks,v->phase_queries[0],v->phase_queries[1],v->phase_queries[2]);}REQUIRE(fclose(details)==0);
 if(state.compiled){bpf_object__close(state.manager);REQUIRE(close(state.views[0])==0);if(state.views[1]!=state.views[0])REQUIRE(close(state.views[1])==0);}for(unsigned g=0;g<2;++g)REQUIRE(munmap((char*)state.bad[g]-page,2*page)==0);REQUIRE(munmap(state.stack,128*1024)==0);printf("groups,rounds,shared_histories,checks,errors,group_sets,file_checks\n2,%u,%u,%u,0,%u,%u\n",PHASES*ROUNDS,PHASES*ROUNDS,state.samples[0].checks+state.samples[1].checks,state.samples[0].group_sets+state.samples[1].group_sets,state.samples[0].file_checks+state.samples[1].file_checks);return 0;
}
