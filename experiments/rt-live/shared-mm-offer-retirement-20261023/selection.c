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
#include <sys/wait.h>
#include <unistd.h>
#include "../../../runtime/link/include/cooperative_views.h"
#define REQUIRE(x) do { if(!(x)){fprintf(stderr,"selection line=%d errno=%d\n",__LINE__,errno);_exit(2);} } while(0)
#define EXPECT(x) do { ++v->checks;REQUIRE(x); } while(0)
struct sample { pid_t pid,tid,pgrp,parent,peer_tid;unsigned group,rounds,checks,group_queries,personality_calls,umask_calls; };
struct shared { pthread_barrier_t barrier;struct sample samples[2];struct bpf_object *manager;int compiled,views[2];void *bad[2],*stack;unsigned previous[2],final;pid_t peer_tid;unsigned offers_closed,parent_closed_windows,pins_after_close,rollback_live,trial_closed,final_pin_closed;int previous_pin,trial_pin,rollback_pin; };
static void meet(struct shared *s){int rc=pthread_barrier_wait(&s->barrier);REQUIRE(!rc||rc==PTHREAD_BARRIER_SERIAL_THREAD);}
static int descriptor_closed(int descriptor){errno=0;int rc=fcntl(descriptor,F_GETFD);return rc==-1&&errno==EBADF;}
static void bind_cpu(unsigned cpu){cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);REQUIRE(sched_setaffinity(0,sizeof(set),&set)==0);}
static void setup(struct shared *s,unsigned group){
 struct sample *v=&s->samples[group];v->group=group;v->pid=getpid();v->tid=syscall(SYS_gettid);v->pgrp=getpgrp();REQUIRE(v->pid==v->tid&&v->pid==v->pgrp);gid_t ids[4];unsigned count=3+group;for(unsigned i=0;i<count;++i)ids[i]=5000+100*group+i/2;REQUIRE(syscall(SYS_setgroups,count,ids)==0&&syscall(SYS_personality,group?0:8)!=-1);v->personality_calls=1;bind_cpu(group);
}
static void queries(struct shared *s,unsigned group,unsigned phase,unsigned round){
 struct sample *v=&s->samples[group];unsigned initial=((phase*32+round)*3+31)&511;
 if(group){++v->umask_calls;syscall(SYS_umask,initial);}meet(s);
 ++v->umask_calls;s->previous[group]=syscall(SYS_umask,(initial+group+1)&511);meet(s);
 if(group){++v->umask_calls;s->final=syscall(SYS_umask,0077);}meet(s);
 int child_first=s->previous[0]==initial&&s->previous[1]==((initial+1)&511),parent_first=s->previous[1]==initial&&s->previous[0]==((initial+2)&511);EXPECT(child_first!=parent_first);EXPECT(s->final==((initial+(child_first?2:1))&511));
 unsigned count=3+group;gid_t ids[4],out[6];const gid_t poison=0xa5a5a5a5U;for(unsigned i=0;i<count;++i)ids[i]=5000+100*group+i/2;memset(out,0xa5,sizeof(out));++v->group_queries;EXPECT(syscall(SYS_getgroups,6,out)==count);for(unsigned i=0;i<6;++i)EXPECT(out[i]==(i<count?ids[i]:poison));
 ++v->group_queries;EXPECT(syscall(SYS_getgroups,0,s->bad[group])==count);
 for(unsigned invalid=0;invalid<2;++invalid){memset(out,0xa5,sizeof(out));++v->group_queries;errno=0;EXPECT(syscall(SYS_getgroups,invalid?-1:(int)count-1,out)==-1&&errno==EINVAL);for(unsigned i=0;i<6;++i)EXPECT(out[i]==poison);}
 ++v->group_queries;errno=0;EXPECT(syscall(SYS_getgroups,6,s->bad[group])==-1&&errno==EFAULT);gid_t *tail=(gid_t*)((char*)s->bad[group]-sizeof(gid_t));tail[-1]=tail[0]=poison;++v->group_queries;errno=0;EXPECT(syscall(SYS_getgroups,6,tail)==-1&&errno==EFAULT);EXPECT(tail[0]==ids[0]);EXPECT(tail[-1]==poison);
 ++v->personality_calls;EXPECT(syscall(SYS_personality,0xffffffffUL)==(group?0:8));++v->rounds;meet(s);
}
static int child(void *opaque){
 struct shared *s=opaque;REQUIRE(setpgid(0,0)==0);struct rt_task_view_owner owner=RT_TASK_VIEW_OWNER_INITIALIZER;
 if(s->compiled)REQUIRE(rt_task_view_owner_init(&owner,s->manager)==0&&rt_task_view_owner_choose(&owner,s->manager,s->views[0])==0);
 setup(s,0);s->samples[0].parent=s->samples[1].pid;s->samples[0].peer_tid=s->peer_tid;
 for(unsigned phase=0;phase<3;++phase){
  if(s->compiled&&phase==1){
   REQUIRE(rt_task_view_trial_begin(&owner,s->manager,s->views[1])==0);s->previous_pin=owner.previous;s->trial_pin=owner.current;REQUIRE(fcntl(s->previous_pin,F_GETFD)==FD_CLOEXEC&&fcntl(s->trial_pin,F_GETFD)==FD_CLOEXEC);
   REQUIRE(close(s->views[0])==0);++s->offers_closed;if(s->views[1]!=s->views[0]){REQUIRE(close(s->views[1])==0);++s->offers_closed;}REQUIRE(descriptor_closed(s->views[0])&&descriptor_closed(s->views[1]));s->pins_after_close=(fcntl(s->previous_pin,F_GETFD)==FD_CLOEXEC)+(fcntl(s->trial_pin,F_GETFD)==FD_CLOEXEC);REQUIRE(s->pins_after_close==2);
  }
  if(s->compiled&&phase==2){REQUIRE(rt_task_view_trial_finish(&owner,s->manager,0)==0);s->rollback_pin=owner.current;s->rollback_live=owner.current==s->previous_pin&&fcntl(owner.current,F_GETFD)==FD_CLOEXEC&&!owner.active;s->trial_closed=descriptor_closed(s->trial_pin);REQUIRE(s->rollback_live&&s->trial_closed); }
  meet(s);for(unsigned round=0;round<32;++round)queries(s,0,phase,round);meet(s);
 }
 if(s->compiled){REQUIRE(rt_task_view_owner_close(&owner,s->manager)==0);s->final_pin_closed=descriptor_closed(s->rollback_pin);REQUIRE(s->final_pin_closed);}return 0;
}
static void *peer(void *opaque){
 struct shared *s=opaque;s->peer_tid=syscall(SYS_gettid);pid_t pid=clone(child,(char*)s->stack+128*1024,CLONE_VM|CLONE_FS|CLONE_FILES|SIGCHLD,s);REQUIRE(pid>0);int status;pid_t waited;do{waited=waitpid(pid,&status,0);}while(waited<0&&errno==EINTR);REQUIRE(waited==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0&&s->samples[0].pid==pid);return NULL;
}
int main(void){
 alarm(180);REQUIRE(setpgid(0,0)==0);struct shared state={0};const char *offered=getenv("RT_WORKLOAD_VIEW_FDS");state.compiled=offered!=NULL;
 if(offered){char *end;long one=strtol(offered,&end,10);REQUIRE(*end==','&&one>=0&&one<=INT_MAX);long two=strtol(end+1,&end,10);REQUIRE(!*end&&two>=0&&two<=INT_MAX);state.views[0]=one;state.views[1]=two;REQUIRE(rt_cooperative_load_manager("/task-manager.o",&state.manager)==0);}
 long page=sysconf(_SC_PAGESIZE);for(unsigned g=0;g<2;++g){void *area=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(area!=MAP_FAILED);state.bad[g]=(char*)area+page;REQUIRE(mprotect(state.bad[g],page,PROT_NONE)==0);}state.stack=mmap(NULL,128*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(state.stack!=MAP_FAILED);
 pthread_barrierattr_t attr;REQUIRE(pthread_barrierattr_init(&attr)==0&&pthread_barrierattr_setpshared(&attr,PTHREAD_PROCESS_SHARED)==0&&pthread_barrier_init(&state.barrier,&attr,2)==0&&pthread_barrierattr_destroy(&attr)==0);setup(&state,1);state.samples[1].parent=getpid();pthread_t worker;REQUIRE(pthread_create(&worker,NULL,peer,&state)==0);
 for(unsigned phase=0;phase<3;++phase){meet(&state);if(state.compiled&&phase){REQUIRE(descriptor_closed(state.views[0])&&descriptor_closed(state.views[1]));++state.parent_closed_windows;}for(unsigned round=0;round<32;++round)queries(&state,1,phase,round);meet(&state);}void *returned;REQUIRE(pthread_join(worker,&returned)==0&&!returned&&pthread_barrier_destroy(&state.barrier)==0);state.samples[1].peer_tid=state.peer_tid;
 FILE *details=fopen("/output/shared-selection-details.csv","w");REQUIRE(details);fprintf(details,"pid,tid,pgrp,parent,peer_tid,group,rounds,checks,group_queries,personality_calls,umask_calls,clone_flags,errors\n");for(int g=1;g>=0;--g){struct sample *v=&state.samples[g];REQUIRE(v->rounds==96&&v->checks==2784&&v->group_queries==576&&v->personality_calls==97&&v->umask_calls==(g?288:96));fprintf(details,"%d,%d,%d,%d,%d,%u,%u,%u,%u,%u,%u,1809,0\n",v->pid,v->tid,v->pgrp,v->parent,v->peer_tid,v->group,v->rounds,v->checks,v->group_queries,v->personality_calls,v->umask_calls);}REQUIRE(fclose(details)==0);
 FILE *ownership=fopen("/output/shared-selection-ownership.csv","w");REQUIRE(ownership);fprintf(ownership,"offers_closed,parent_closed_windows,pins_after_close,rollback_live,trial_closed,final_pin_closed,previous_pin,trial_pin,rollback_pin,errors\n");
 if(state.compiled){REQUIRE(state.offers_closed==2&&state.parent_closed_windows==2&&state.pins_after_close==2&&state.rollback_live&&state.trial_closed&&state.final_pin_closed);fprintf(ownership,"%u,%u,%u,%u,%u,%u,%d,%d,%d,0\n",state.offers_closed,state.parent_closed_windows,state.pins_after_close,state.rollback_live,state.trial_closed,state.final_pin_closed,state.previous_pin,state.trial_pin,state.rollback_pin);}REQUIRE(fclose(ownership)==0);
 if(state.compiled)bpf_object__close(state.manager);for(unsigned g=0;g<2;++g)REQUIRE(munmap((char*)state.bad[g]-page,2*page)==0);REQUIRE(munmap(state.stack,128*1024)==0);printf("groups,rounds,shared_histories,checks,errors\n2,96,96,%u,0\n",state.samples[0].checks+state.samples[1].checks);return 0;
}
