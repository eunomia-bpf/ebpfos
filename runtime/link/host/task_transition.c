// SPDX-License-Identifier: GPL-2.0-only
/* Focused execution check of the shared RT task manager and kernel views. */
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fcntl.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include "../../../experiments/rt-live/task_views_client.h"
#ifdef RT_NATIVE_TASKS
#include "native_btf.h"
static const char *const native_modules[]={"rt_task_native1","rt_task_native2","rt_task_native3","rt_task_native4"};
#endif

static uint64_t now(void)
{struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void check(int actual,int expected,const char *operation)
{
 printf("check,%s,%d,%d,%llu\n",operation,actual,expected,(unsigned long long)now());fflush(stdout);
 if(actual!=expected)exit(2);
}
static struct bpf_object *load(const char *path,int component)
{
 struct bpf_object *object=bpf_object__open_file(path,NULL);
 check(libbpf_get_error(object),0,"open-bpf");
 struct bpf_program *p;
 bpf_object__for_each_program(p,object)
  bpf_program__set_flags(p,BPF_F_SLEEPABLE|(component?BPF_F_EBPFOS_COMPONENT:0));
 int rc=bpf_object__load(object);check(rc,0,"stock-load");
 return object;
}
static void transfer(int fd,void *buffer,size_t bytes,int writing)
{
 ssize_t result=writing?write(fd,buffer,bytes):read(fd,buffer,bytes);
 if(result!=(ssize_t)bytes){perror("pipe");exit(3);}
}
struct observation {long first,min,max;uint64_t begin,end;};
static void child_fds(int output,int control)
{
 /* Keep only the two pipes. Code is owned by the active task view, never
  * accidentally by inherited loader, program, map or view descriptors. */
 int low=output<control?output:control,high=output>control?output:control;
 if(low>3)syscall(SYS_close_range,3,low-1,0);
 if(high>low+1)syscall(SYS_close_range,low+1,high-1,0);
 syscall(SYS_close_range,high+1,~0U,0);
 check(setuid(65534),0,"child-drop-privileges");
}
static void child(int output,int control)
{
 child_fds(output,control);
 struct observation result={.begin=now()};
 result.first=syscall(SYS_sched_get_priority_min,SCHED_FIFO);
 result.min=syscall(SYS_sched_get_priority_min,SCHED_FIFO);
 result.max=syscall(SYS_sched_get_priority_max,SCHED_FIFO);result.end=now();
 transfer(output,&result,sizeof(result),1);
 for(;;){
  int expected;transfer(control,&expected,sizeof(expected),0);if(!expected)break;
  result=(struct observation){.begin=now()};
  result.min=syscall(SYS_sched_get_priority_min,SCHED_FIFO);
  result.max=syscall(SYS_sched_get_priority_max,SCHED_FIFO);result.end=now();
  transfer(output,&result,sizeof(result),1);
 }
 _exit(0);
}
static int prepare(struct bpf_object *manager,struct bpf_object *version,struct btf *native,unsigned generation,int *id)
{
 const char *names[]={"__x64_sys_sched_get_priority_min","__x64_sys_sched_get_priority_max"};
 int program=bpf_program__fd(bpf_object__next_program(version,NULL));
 struct bpf_prog_info info={};unsigned size=sizeof(info);
 check(bpf_obj_get_info_by_fd(program,&info,&size),0,"program-info");*id=info.id;
 struct rt_task_request request={.operation=4,.count=2,.generation=generation};
 for(unsigned j=0;j<2;++j)request.sources[j]=(struct rt_function_view_source){program,
  btf__find_by_name_kind(native,names[j],BTF_KIND_FUNC),
  btf__find_by_name_kind(bpf_object__btf(version),names[j],BTF_KIND_FUNC)};
 int fd=rt_task_view_request(manager,&request);if(fd<0)check(fd,0,"prepare-view");return fd;
}
#ifdef RT_NATIVE_TASKS
static int prepare_native(struct bpf_object *manager,const char *manifest,struct btf *native,unsigned index)
{
 int descriptor=-1;struct btf *types=rt_module_btf_open(native_modules[index],native,&descriptor);
 check(types!=NULL,1,"module-btf");
 struct rt_task_request request={.operation=9,.count=2,.generation=index+1,.descriptor=descriptor};
 FILE *f=fopen(manifest,"r");check(f!=NULL,1,"native-manifest");
 for(unsigned i=0;i<2;++i){
  char source[256],target[256],other[256];check(fscanf(f,"%255s %255s %255s",source,target,other),3,"native-export");
  int original=btf__find_by_name_kind(native,source,BTF_KIND_FUNC),replacement=btf__find_by_name_kind(types,target,BTF_KIND_FUNC);
  check(original>0&&replacement>0,1,"native-types");
  request.native_sources[i]=(struct rt_function_view_native_source){original,replacement};
 }
 fclose(f);
 unsigned replacement=request.native_sources[1].replacement;
 request.native_sources[1].replacement=request.native_sources[1].native_function;
 check(rt_task_view_request(manager,&request),-EPROTOTYPE,"native-invalid-last-export");
 request.native_sources[1].replacement=replacement;
 if(!index){
  unsigned original=request.native_sources[1].native_function;
  request.native_sources[1].native_function=btf__find_by_name_kind(native,"__x64_sys_bpf",BTF_KIND_FUNC);
  int forbidden=rt_task_view_request(manager,&request);check(forbidden>=0,1,"control-provider");
  struct rt_task_request importing={.operation=8,.generation=index+1,.descriptor=forbidden};
  check(rt_task_view_request(manager,&importing),-EBUSY,"control-entry-import-refused");
  close(forbidden);request.native_sources[1].native_function=original;
  check(syscall(SYS_sched_get_priority_min,SCHED_FIFO),1,"failed-import-keeps-original");
 }
 int provider=rt_task_view_request(manager,&request);check(provider>=0,1,"native-provider");
 request=(struct rt_task_request){.operation=8,.generation=index+1,.descriptor=-99};
 check(rt_task_view_request(manager,&request),-EBADF,"invalid-import");
 request.descriptor=provider;
 int view=rt_task_view_request(manager,&request);check(view>=0,1,"import-native-task");
 close(provider);close(descriptor);btf__free(types);
 return view;
}
#endif
static int selected_max(int minimum)
{
#ifdef RT_NATIVE_TASKS
 return 100-minimum;
#else
 return minimum+10;
#endif
}
static void benchmark(int expected,const char *label)
{
 for(unsigned sample=0;sample<20;++sample){
  long sum=0;unsigned calls=100000;uint64_t begin=now();
  for(unsigned i=0;i<calls;++i)sum+=syscall(SYS_sched_get_priority_min,SCHED_FIFO);
  uint64_t end=now();check(sum,calls*expected,"batch-sum");
  printf("batch,%s,%u,%u,%llu,%llu\n",label,sample,calls,(unsigned long long)begin,(unsigned long long)end);
 }
}
static void wait_read(pid_t pid,int descriptor)
{
 char path[80];snprintf(path,sizeof(path),"/proc/%d/syscall",pid);
 for(unsigned attempt=0;attempt<1000;++attempt){
  FILE *f=fopen(path,"r");long call=-1;unsigned long fd=~0UL;
  if(f){if(fscanf(f,"%ld %lx",&call,&fd)!=2)call=-1;fclose(f);}
  if(call==SYS_read&&fd==(unsigned)descriptor)return;
  usleep(1000);
 }
 check(0,1,"child-blocked-in-control-read");
}
int main(int argc,char **argv)
{
 setbuf(stdout,NULL);
 if(argc==2&&!strcmp(argv[1],"native")){benchmark(1,"separate_native");return 0;}
 if(argc!=7)return 1;
 struct btf *native=btf__load_vmlinux_btf();check(libbpf_get_error(native),0,"native-btf");
 struct bpf_object *manager=load(argv[1],0),*versions[5]={};int views[5],ids[5]={};
 for(unsigned i=0;i<4;++i){
#ifdef RT_NATIVE_TASKS
  views[i]=prepare_native(manager,argv[i+2],native,i);
#else
  versions[i]=load(argv[i+2],1);
  views[i]=prepare(manager,versions[i],native,i+1,&ids[i]);
#endif
 }
 benchmark(1,"native_before");
 check(rt_task_view_select(manager,views[1]),0,"benchmark-select");
#ifdef RT_NATIVE_TASKS
 struct rt_task_request revoke={.operation=10};
 check(rt_task_view_request(manager,&revoke),-EOPNOTSUPP,"native-view-needs-explicit-rollback");
#endif
 benchmark(3,"selected");
 check(rt_task_view_select(manager,-1),0,"benchmark-restore");
 benchmark(1,"native_after");
 check(rt_task_view_select(manager,views[0]),0,"select-old");
 int results[2],commands[2];check(pipe(results),0,"result-pipe");check(pipe(commands),0,"control-pipe");
 pid_t pid=fork();if(!pid)child(results[1],commands[0]);check(pid<0,0,"fork");
 close(results[1]);close(commands[0]);
 check(rt_task_view_select(manager,-1),0,"parent-native");
 int pidfd=syscall(SYS_pidfd_open,pid,0);if(pidfd<0)check(-errno,0,"pidfd-open");
 unsigned entered=0;
 for(unsigned attempt=0;attempt<1000&&!entered;++attempt){
#ifdef RT_NATIVE_TASKS
  char path[80],line[256];snprintf(path,sizeof(path),"/proc/%d/stack",pid);
  FILE *f=fopen(path,"r");
  if(f){while(fgets(line,sizeof(line),f))if(strstr(line,native_modules[0])){printf("held-native-stack,%s",line);entered=1;break;}fclose(f);}
#else
  FILE *f=fopen("/sys/module/rt_revoke_hold/parameters/entered","r");
  if(f){if(fscanf(f,"%u",&entered)!=1)entered=0;fclose(f);}
#endif
  if(!entered)usleep(1000);
 }
 check(entered,1,"old-unit-entered");uint64_t request_time=now();
 check(rt_task_view_pending(manager,pidfd,1),0,"cancel-no-request");
 check(rt_task_view_queue(manager,-99,views[0],views[1]),-EBADF,"invalid-pidfd");
 check(rt_task_view_queue(manager,pidfd,-99,views[1]),-EBADF,"invalid-expected");
 check(rt_task_view_queue(manager,pidfd,-1,views[1]),-ESTALE,"stale-original");
 check(rt_task_view_queue(manager,pidfd,views[0],-99),-EBADF,"invalid-next");
 check(rt_task_view_pending(manager,pidfd,0),0,"refused-no-pending");
 check(rt_task_view_queue(manager,pidfd,views[0],views[1]),0,"queue-held-unit");
 check(rt_task_view_pending(manager,pidfd,0),1,"held-unit-pending");
 check(rt_task_view_queue(manager,pidfd,views[0],views[2]),-EBUSY,"duplicate-pending");
 check(rt_task_view_pending(manager,pidfd,1),1,"cancel-held");
 check(rt_task_view_pending(manager,pidfd,0),0,"cancel-cleared");
 check(rt_task_view_queue(manager,pidfd,views[0],views[1]),0,"requeue-held-unit");
 check(rt_task_view_pending(manager,pidfd,0),1,"requeued-pending");
 close(views[0]);views[0]=-1;bpf_object__close(versions[0]);versions[0]=NULL;
 const char *held_module="rt_revoke_hold";
#ifdef RT_NATIVE_TASKS
 held_module=native_modules[0];
#endif
 errno=0;int unload=syscall(SYS_delete_module,held_module,O_NONBLOCK),unload_errno=errno;
 check(unload,-1,"old-helper-pinned");check(unload_errno,EWOULDBLOCK,"old-helper-pinned-errno");
 check(syscall(SYS_sched_get_priority_min,SCHED_FIFO),1,"unselected-parent");
 struct observation observed;transfer(results[0],&observed,sizeof(observed),0);
 printf("held,%ld,%ld,%ld,%llu,%llu,%llu\n",observed.first,observed.min,observed.max,
  (unsigned long long)observed.begin,(unsigned long long)request_time,(unsigned long long)observed.end);
 check(observed.first,2,"old-call-completes-old");check(observed.min,3,"new-min");check(observed.max,selected_max(3),"new-max");
 check(rt_task_view_pending(manager,pidfd,0),0,"published");
 /* Two more generations, then a predecessor and original-code rollback.
  * The child is blocked in native read between commands; notify-resume does
  * not wake it. Every complete table changes only when read returns. */
 int previous=views[1],nexts[]={views[2],views[3],views[1],-1};
 int expected_min[]={4,5,3,1},expected_max[]={selected_max(4),selected_max(5),selected_max(3),99};
 for(unsigned i=0;i<4;++i){
  wait_read(pid,commands[0]);
  check(rt_task_view_queue(manager,pidfd,-1,nexts[i]),-ESTALE,"stale-view");
  uint64_t begin=now();check(rt_task_view_queue(manager,pidfd,previous,nexts[i]),0,"queue-generation");
  check(rt_task_view_pending(manager,pidfd,0),1,"blocked-read-pending");
  int expected=expected_min[i];transfer(commands[1],&expected,sizeof(expected),1);
  transfer(results[0],&observed,sizeof(observed),0);
  printf("transition,%u,%llu,%llu\n",i,(unsigned long long)begin,(unsigned long long)now());
  check(observed.min,expected_min[i],"generation-min");check(observed.max,expected_max[i],"generation-max");
  check(rt_task_view_pending(manager,pidfd,0),0,"generation-published");previous=nexts[i];
 }
 int finish=0;transfer(commands[1],&finish,sizeof(finish),1);int status;check(waitpid(pid,&status,0),pid,"join");check(status,0,"child-exit");
 check(rt_task_view_queue(manager,pidfd,-1,views[1]),-ESRCH,"exited-task");close(pidfd);
 close(results[0]);close(commands[1]);
 /* A fault cancels an already queued update before returning to userspace. */
 versions[4]=load(argv[6],1);views[4]=prepare(manager,versions[4],native,5,&ids[4]);
 check(rt_task_view_select(manager,views[4]),0,"select-fault");
 check(pipe(results),0,"fault-result-pipe");check(pipe(commands),0,"fault-control-pipe");
 pid=fork();
 if(!pid){
  child_fds(results[1],commands[0]);struct observation fault={.begin=now()};
  errno=0;long first=syscall(SYS_sched_get_priority_min,SCHED_FIFO);fault.first=first<0?-errno:first;
  fault.min=syscall(SYS_sched_get_priority_min,SCHED_FIFO);fault.max=syscall(SYS_sched_get_priority_max,SCHED_FIFO);fault.end=now();
  transfer(results[1],&fault,sizeof(fault),1);_exit(0);
 }
 check(pid<0,0,"fault-fork");close(results[1]);close(commands[0]);
 check(rt_task_view_select(manager,-1),0,"fault-parent-native");
 pidfd=syscall(SYS_pidfd_open,pid,0);if(pidfd<0)check(-errno,0,"fault-pidfd");
 char path[80];snprintf(path,sizeof(path),"/proc/%d/syscall",pid);int holding=0;
 for(unsigned attempt=0;attempt<1000&&!holding;++attempt){
  FILE *f=fopen(path,"r");long nr=-1;if(f){if(fscanf(f,"%ld",&nr)!=1)nr=-1;fclose(f);}
  holding=nr==SYS_sched_get_priority_min;if(!holding)usleep(1000);
 }
 check(holding,1,"fault-old-call-on-stack");
 check(rt_task_view_queue(manager,pidfd,views[4],views[1]),0,"queue-before-fault");
 check(rt_task_view_pending(manager,pidfd,0),1,"fault-request-pending");
 transfer(results[0],&observed,sizeof(observed),0);
 check(observed.first,-ERANGE,"old-call-fault");check(observed.min,1,"fault-keeps-native-min");check(observed.max,99,"fault-keeps-native-max");
 check(waitpid(pid,&status,0),pid,"fault-join");check(status,0,"fault-child-exit");
 close(pidfd);close(results[0]);close(commands[1]);
 /* An exiting task drops its pending lease without executing that version. */
 check(pipe(results),0,"exit-result-pipe");check(pipe(commands),0,"exit-control-pipe");
 pid=fork();
 if(!pid){child_fds(results[1],commands[0]);int value;transfer(commands[0],&value,sizeof(value),0);_exit(4);}
 check(pid<0,0,"exit-fork");close(results[1]);close(commands[0]);
 wait_read(pid,commands[0]);pidfd=syscall(SYS_pidfd_open,pid,0);if(pidfd<0)check(-errno,0,"exit-pidfd");
 int incoming=views[4];
#ifdef RT_NATIVE_TASKS
 incoming=views[3];
#endif
 check(rt_task_view_queue(manager,pidfd,-1,incoming),0,"queue-exiting-task");
 check(rt_task_view_pending(manager,pidfd,0),1,"exit-request-pending");
 for(unsigned i=0;i<5;++i){if(views[i]>=0)close(views[i]);if(versions[i])bpf_object__close(versions[i]);}
 check(kill(pid,SIGKILL),0,"kill-pending-task");check(waitpid(pid,&status,0),pid,"exit-join");check(WTERMSIG(status),SIGKILL,"pending-task-killed");
 close(pidfd);close(results[0]);close(commands[1]);
 for(unsigned i=0;i<5;++i){
  if(!ids[i])continue;
  int fd=-1,error=0;
  for(unsigned attempt=0;attempt<500;++attempt){fd=bpf_prog_get_fd_by_id(ids[i]);error=fd<0?-errno:0;if(fd<0)break;close(fd);usleep(10000);}
  check(error,-ENOENT,"program-retired");
 }
#ifdef RT_NATIVE_TASKS
 for(unsigned i=0;i<4;++i){
  int result=-1;
  for(unsigned attempt=0;attempt<500;++attempt){
   errno=0;result=syscall(SYS_delete_module,native_modules[i],O_NONBLOCK);int error=result?-errno:0;
   printf("unload-native,%s,%u,%d,%llu\n",native_modules[i],attempt,error,(unsigned long long)now());
   if(error!=-EWOULDBLOCK)break;
   usleep(10000);
  }
  check(result,0,"native-module-unloaded");
 }
#endif
 int unloaded=-1;
 for(unsigned attempt=0;attempt<500;++attempt){
  errno=0;unloaded=syscall(SYS_delete_module,"rt_revoke_hold",O_NONBLOCK);int error=unloaded?-errno:0;
  printf("unload,%u,%d,%llu\n",attempt,error,(unsigned long long)now());
  if(error!=-EWOULDBLOCK)break;
  usleep(10000);
 }
 check(unloaded,0,"old-helper-unloaded");
 bpf_object__close(manager);btf__free(native);benchmark(1,"native_final");return 0;
}
