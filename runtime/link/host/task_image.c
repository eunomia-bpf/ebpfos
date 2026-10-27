// SPDX-License-Identifier: GPL-2.0-only
/* Observe resident Linux syscall versions through ordinary waits. */
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <limits.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "../../../experiments/rt-live/task_views_client.h"

static uint64_t now(void)
{struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void check(long actual,long expected,const char *label)
{printf("check,%s,%ld,%ld\n",label,actual,expected);fflush(stdout);if(actual!=expected)exit(2);}
static void transfer(int fd,void *data,size_t bytes,int writing)
{
 char *p=data;
 while(bytes){ssize_t n=writing?write(fd,p,bytes):read(fd,p,bytes);if(n<0&&errno==EINTR)continue;
  if(n<=0){perror("pipe");exit(3);}p+=n;bytes-=n;}
}
struct worker {pid_t pid;int release,report,pidfd;};
struct message {long child,result,status;uint64_t begin,end;};
static void keep_pipes(int a,int b)
{
 int low=a<b?a:b,high=a>b?a:b;
 if(low>3)syscall(SYS_close_range,3,low-1,0);
 if(high>low+1)syscall(SYS_close_range,low+1,high-1,0);
 syscall(SYS_close_range,high+1,~0U,0);
}
static struct worker start(unsigned rounds)
{
 int release[2],report[2];check(pipe(release),0,"release-pipe");check(pipe(report),0,"report-pipe");
 pid_t worker=fork();if(worker<0){perror("fork");exit(3);}
 if(!worker){
  keep_pipes(release[0],report[1]);
  for(unsigned round=0;round<rounds;++round){
   pid_t child=fork();if(child<0)_exit(3);
   if(!child){char byte;transfer(release[0],&byte,1,0);_exit(20+round);}
   struct message m={.child=child,.begin=now()};transfer(report[1],&m,sizeof(m),1);
   int status=0;m.result=syscall(SYS_wait4,child,&status,0,NULL);m.status=status;m.end=now();
   transfer(report[1],&m,sizeof(m),1);
  }
  char finish;transfer(release[0],&finish,1,0);
  _exit(0);
 }
 close(release[0]);close(report[1]);
 int pidfd=syscall(SYS_pidfd_open,worker,0);check(pidfd>=0,1,"pidfd");
 return (struct worker){worker,release[1],report[0],pidfd};
}
static void stack(struct worker *worker,const char *name,const char *phase,unsigned round)
{
 char path[80],line[512];snprintf(path,sizeof(path),"/proc/%d/stack",worker->pid);
 for(unsigned attempt=0;attempt<5000;++attempt){
  FILE *f=fopen(path,"r");if(!f){perror(path);exit(3);}
  int found=0;while(fgets(line,sizeof(line),f))if(strstr(line,name)){
   printf("stack,%s,%u,%d,%s,%s",phase,round,worker->pid,name,line);fflush(stdout);found=1;break;}
  fclose(f);if(found)return;usleep(1000);
 }
 check(0,1,"expected-wait-stack");
}
static struct message ready(struct worker *w)
{struct message m;transfer(w->report,&m,sizeof(m),0);check(m.child>0,1,"wait-child-ready");return m;}
static struct message release(struct worker *w,unsigned round,long delta)
{
 char byte=1;struct message m;transfer(w->release,&byte,1,1);transfer(w->report,&m,sizeof(m),0);
 check(m.result,m.child+delta,"wait-returned-child");check(m.status,(20+round)<<8,"wait-child-status");return m;
}
static void finish(struct worker *w)
{char byte=1;transfer(w->release,&byte,1,1);int status;check(waitpid(w->pid,&status,0),w->pid,"worker-join");check(status,0,"worker-status");close(w->pidfd);close(w->report);close(w->release);}
static int prepare(struct bpf_object *manager,struct btf *types,const char *source,const char *target,unsigned generation)
{
 int original=btf__find_by_name_kind(types,source,BTF_KIND_FUNC),replacement=btf__find_by_name_kind(types,target,BTF_KIND_FUNC);
 check(original>0&&replacement>0,1,"resident-types");
 struct rt_task_request r={.operation=11,.count=1,.generation=generation};
 r.native_sources[0]=(struct rt_function_view_native_source){original,replacement};
 int provider=rt_task_view_request(manager,&r);check(provider>=0,1,"resident-provider");
 r=(struct rt_task_request){.operation=8,.generation=generation,.descriptor=provider};
 int view=rt_task_view_request(manager,&r);check(view>=0,1,"resident-task-view");close(provider);return view;
}
int main(int argc,char **argv)
{
 if(argc==2&&!strcmp(argv[1],"native")){
  struct worker worker=start(4);
  for(unsigned round=0;round<4;++round){ready(&worker);release(&worker,round,0);}
  finish(&worker);return 0;
 }
 if(argc!=3&&argc!=5&&argc!=7)return 1;
 unsigned long workers=1;const char *count=getenv("RT_TASK_WORKERS");
 if(count){char *end;workers=strtoul(count,&end,10);if(*end||!workers||workers>UINT_MAX)return 1;}
 long deltas[2]={0,0};
 if(argc>=5){char *end;for(int i=0;i<2;++i){deltas[i]=strtol(argv[3+i],&end,10);if(*end)return 1;}}
 printf("source-return-deltas,%ld,%ld\n",deltas[0],deltas[1]);
 if(workers!=1)printf("changing-tasks,%lu\n",workers);
 struct bpf_object *manager=bpf_object__open_file(argv[1],NULL);check(libbpf_get_error(manager),0,"manager-open");
 struct bpf_program *program;bpf_object__for_each_program(program,manager)bpf_program__set_flags(program,BPF_F_SLEEPABLE);
 check(bpf_object__load(manager),0,"manager-stock-load");
 struct btf *types=btf__load_vmlinux_btf();check(libbpf_get_error(types),0,"resident-btf");
 char source[256],targets[2][256];FILE *f=fopen(argv[2],"r");check(f!=NULL,1,"unit-manifest");
 check(fscanf(f,"%255s %255s %255s",source,targets[0],targets[1]),3,"unit-entry");
 char extra;check(fscanf(f," %c",&extra),EOF,"complete-singleton-unit");fclose(f);
 const char *stack_names[]={argc==7?argv[5]:targets[0],argc==7?argv[6]:targets[1]};
 int views[2]={prepare(manager,types,source,targets[0],1),prepare(manager,types,source,targets[1],2)};
 check(rt_task_view_select(manager,views[0]),0,"select-first");
 struct worker *changing=calloc(workers,sizeof(*changing));
 struct message *began=calloc(workers,sizeof(*began));
 uint64_t *queued=calloc(workers,sizeof(*queued));
 if(!changing||!began||!queued){perror("workers");return 3;}
 for(unsigned long i=0;i<workers;++i)changing[i]=start(4);
 struct worker peer=start(1);
 check(rt_task_view_select(manager,-1),0,"parent-native");struct worker native=start(1);
 ready(&peer);ready(&native);stack(&peer,stack_names[0],"peer",0);stack(&native,source,"native",0);
 int generations[]={1,2,1,0},next[]={views[1],views[0],-1},previous=views[0];
 for(unsigned round=0;round<4;++round){
  const char *expected=generations[round]?stack_names[generations[round]-1]:source;
  for(unsigned long i=0;i<workers;++i){
   began[i]=ready(&changing[i]);stack(&changing[i],expected,"before",round);queued[i]=0;
   if(round<3){
    check(rt_task_view_queue(manager,changing[i].pidfd,-1,next[round]),-ESTALE,"stale-view");
    queued[i]=now();check(rt_task_view_queue(manager,changing[i].pidfd,previous,next[round]),0,"queue-while-waiting");
    check(rt_task_view_pending(manager,changing[i].pidfd,0),1,"old-wait-pending");
    stack(&changing[i],expected,"after-queue",round);
   }
  }
  stack(&peer,stack_names[0],"peer",round+1);stack(&native,source,"native",round+1);
  for(unsigned long i=0;i<workers;++i){
   struct message ended=release(&changing[i],round,generations[round]?deltas[generations[round]-1]:0);
   check(rt_task_view_pending(manager,changing[i].pidfd,0),0,"published-at-return");
   printf("wait,%u,%d,%llu,%llu,%llu\n",round,generations[round],(unsigned long long)began[i].begin,(unsigned long long)queued[i],(unsigned long long)ended.end);
  }
  if(round<3)previous=next[round];
 }
 release(&peer,0,deltas[0]);release(&native,0,0);
 for(unsigned long i=0;i<workers;++i)finish(&changing[i]);
 finish(&peer);finish(&native);
 for(unsigned long i=0;i<workers;++i)check(rt_task_view_queue(manager,changing[i].pidfd,-1,views[0]),-EBADF,"closed-target");
 free(changing);free(began);free(queued);
 close(views[0]);close(views[1]);btf__free(types);bpf_object__close(manager);return 0;
}
