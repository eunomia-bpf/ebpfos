// SPDX-License-Identifier: GPL-2.0-only
static unsigned replacement_queries(struct shared *s,unsigned index)
{
 unsigned slot=2,checks=priority_errors(s,2,index),uid[3],gid[3],cpu=UINT_MAX,node=UINT_MAX;gid_t groups[4]={UINT_MAX,UINT_MAX,UINT_MAX,UINT_MAX};
 CHECK(syscall(SYS_getuid)==0);CHECK(syscall(SYS_geteuid)==0);CHECK(syscall(SYS_getgid)==0);CHECK(syscall(SYS_getegid)==0);
 CHECK(syscall(SYS_getresuid,uid,uid+1,uid+2)==0);CHECK(uid[0]==0&&uid[1]==0&&uid[2]==0);
 CHECK(syscall(SYS_getresgid,gid,gid+1,gid+2)==0);CHECK(gid[0]==0&&gid[1]==0&&gid[2]==0);
 CHECK(syscall(SYS_getgroups,4,groups)==0);CHECK(groups[0]==UINT_MAX&&groups[3]==UINT_MAX);
 CHECK(syscall(SYS_getcpu,&cpu,&node,NULL)==0);CHECK(cpu<CPU_SETSIZE&&node==0);
 return checks;
}
static int replacement_child_run(int memory,int executable,unsigned child)
{
 alarm(30);struct shared *s=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,memory,0);if(s==MAP_FAILED)return 2;
 unsigned slot=2,index=0,checks=0;errno=0;CHECK(fcntl(executable,F_GETFD)==-1&&errno==EBADF);CHECK(!(fcntl(memory,F_GETFD)&FD_CLOEXEC));CHECK(getpid()==s->replacement_children[child].pid&&getpgrp()==getpid());
 DIR *directory=opendir("/proc/self/fd");CHECK(directory!=NULL);unsigned extra=0;struct dirent *entry;
 while((entry=readdir(directory))){char *end;long fd=strtol(entry->d_name,&end,10);if(*end)continue;if(fd>2&&fd!=memory&&fd!=dirfd(directory))extra++;}
 CHECK(closedir(directory)==0);CHECK(extra==0);uint64_t begin=now();s->replacement_children[child].begin_ns=begin;atomic_store(&s->replacement_children[child].ready,1);
 while(!atomic_load(&s->replacement_children[child].stop)&&!atomic_load(&s->failure)){
  checks=replacement_queries(s,index++);atomic_store(&s->replacement_children[child].checks,checks);atomic_fetch_add(&s->replacement_children[child].rounds,1);usleep(1000);
 }
 atomic_store(&s->replacement_children[child].cleanup,1);uint64_t end=now();unsigned query_checks=checks;FILE *out=fopen(child?"/output/replacement-peer.csv":"/output/replacement-child.csv","w");CHECK(out!=NULL);
 fprintf(out,"pid,parent,pgrp,rounds,checks,exec_fd_closed,only_memory_fd,begin_ns,end_ns,errors\n%d,%d,%d,%llu,%u,1,1,%llu,%llu,0\n",getpid(),getppid(),getpgrp(),(unsigned long long)atomic_load(&s->replacement_children[child].rounds),query_checks,(unsigned long long)begin,(unsigned long long)end);
 CHECK(fclose(out)==0);return atomic_load(&s->failure)?1:0;
}
static void replacement_child_exec(struct shared *s,unsigned child)
{
 s->replacement_children[child].pid=getpid();if(setpgid(0,0)){atomic_store(&s->failure,1);_exit(2);}
 int memory=open(PROGRESS,O_RDWR),executable=open("/probe",O_PATH|O_CLOEXEC);
 if(memory<0||executable<0||syscall(SYS_close_range,3u,~0u,CLOSE_RANGE_CLOEXEC)||fcntl(memory,F_SETFD,0)){atomic_store(&s->failure,1);_exit(2);}
 char memory_text[32],executable_text[32],child_text[16];snprintf(child_text,sizeof(child_text),"%u",child);snprintf(memory_text,sizeof(memory_text),"%d",memory);snprintf(executable_text,sizeof(executable_text),"%d",executable);
 char *args[]={"probe","--replacement-child-resume",memory_text,executable_text,child_text,NULL};syscall(SYS_execveat,executable,"",args,environ,AT_EMPTY_PATH);atomic_store(&s->failure,1);_exit(2);
}
static int replacement_child_control(const char *mode,unsigned child)
{
 alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;
 if(!strcmp(mode,"--replacement-child-zombie-progress")||!strcmp(mode,"--replacement-child-reap")){
  if(!atomic_load(&s->replacement_children[child].zombie)||atomic_load(&s->replacement_children[child].reaped)||!zombie(s->replacement_children[child].pid))return 2;
  uint64_t frozen=atomic_load(&s->replacement_children[child].rounds);
  if(!strcmp(mode,"--replacement-child-reap")){
   s->replacement_children[child].reap_request_ns=now();atomic_store(&s->replacement_children[child].reap,1);
   while(!atomic_load(&s->replacement_children[child].reaped)&&!atomic_load(&s->failure))usleep(1000);
   puts("child_reaped,signal,cleanup_ran,errors\n1,9,0,0");
  }else{
   uint64_t before[2]={atomic_load(&s->thread_iterations[0]),atomic_load(&s->thread_iterations[1])};
   while((atomic_load(&s->thread_iterations[0])<=before[0]||atomic_load(&s->thread_iterations[1])<=before[1])&&!atomic_load(&s->failure))usleep(1000);
   if(!zombie(s->replacement_children[child].pid))return 2;
   puts("child_zombie,child_frozen,old_versions_progressed,errors\n1,1,2,0");
  }
  int errors=atomic_load(&s->failure)||atomic_load(&s->replacement_children[child].rounds)!=frozen;return munmap(s,4096)?2:errors?1:0;
 }
 if(!strcmp(mode,"--replacement-fork")){
  atomic_store(&s->replacement_fork,1);
  for(unsigned peer=0;peer<2;peer++)while(!atomic_load(&s->replacement_children[peer].ready)&&!atomic_load(&s->failure))usleep(1000);
 }
 uint64_t first_frozen=atomic_load(&s->replacement_children[0].rounds);
 if(child&&(!atomic_load(&s->replacement_children[0].reaped)||!atomic_load(&s->replacement_closed)))return 2;
 while(!atomic_load(&s->replacement_children[child].ready)&&!atomic_load(&s->failure))usleep(1000);
 uint64_t before=atomic_load(&s->replacement_children[child].rounds);
 while(atomic_load(&s->replacement_children[child].rounds)<=before+1&&!atomic_load(&s->failure))usleep(1000);
 if(!strcmp(mode,"--replacement-child-kill")){
  atomic_store(&s->replacement_children[child].kill,1);while(!atomic_load(&s->replacement_children[child].zombie)&&!atomic_load(&s->failure))usleep(1000);if(!zombie(s->replacement_children[child].pid))return 2;
  if(atomic_load(&s->replacement_children[child].cleanup))return 2;puts("child_zombie,signal,cleanup_ran,errors\n1,9,0,0");
 }else if(!strcmp(mode,"--replacement-child-progress")){
  if(!atomic_load(&s->replacement_closed))return 2;
  if(child){
   uint64_t old[2]={atomic_load(&s->thread_iterations[0]),atomic_load(&s->thread_iterations[1])};
   while((atomic_load(&s->thread_iterations[0])<=old[0]||atomic_load(&s->thread_iterations[1])<=old[1])&&!atomic_load(&s->failure))usleep(1000);
   if(atomic_load(&s->replacement_children[0].rounds)!=first_frozen)return 2;
  }
  puts("parent_restored,child_progressed,errors\n1,1,0");
 }else puts("forked,exec_completed,progress,errors\n1,1,1,0");
 int errors=atomic_load(&s->failure);return munmap(s,4096)?2:errors?1:0;
}
static int replacement_control(const char *mode)
{
 alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;
 if(!strcmp(mode,"--replacement-live"))atomic_store(&s->replacement_start,1);
 while(!atomic_load(&s->replacement_ready)&&!atomic_load(&s->failure))usleep(1000);
 uint64_t before=atomic_load(&s->replacement_rounds);
 while(atomic_load(&s->replacement_rounds)<=before+1&&!atomic_load(&s->failure))usleep(1000);
 if(!strcmp(mode,"--replacement-stop")){
  atomic_store(&s->replacement_stop,1);
  while(!atomic_load(&s->replacement_closed)&&!atomic_load(&s->failure))usleep(1000);
  puts("stopped,errors\n1,0");
 }else puts("running,progress,errors\n1,1,0");
 int errors=atomic_load(&s->failure);return munmap(s,4096)?2:errors?1:0;
}
static int replacement_child_tick(struct shared *s,unsigned child)
{
 if(s->replacement_children[child].pid&&!atomic_load(&s->replacement_children[child].reaped)){
  if(atomic_load(&s->replacement_children[child].kill)&&!atomic_load(&s->replacement_children[child].kill_sent)){
   pid_t pid=s->replacement_children[child].pid;if(pid<=0||pid==getpgrp()||!atomic_load(&s->replacement_children[child].ready))return -EINVAL;
   if(kill(-pid,SIGKILL))return -errno;atomic_store(&s->replacement_children[child].kill_sent,1);
  }
  if(!atomic_load(&s->replacement_children[child].reap)){
   siginfo_t info={0};if(waitid(P_PID,s->replacement_children[child].pid,&info,WEXITED|WNOHANG|WNOWAIT))return -errno;
   if(info.si_pid){
    if(!atomic_load(&s->replacement_children[child].kill_sent)||info.si_code!=CLD_KILLED||info.si_status!=SIGKILL||atomic_load(&s->replacement_children[child].cleanup))return -ECHILD;
    if(!atomic_load(&s->replacement_children[child].zombie)){s->replacement_children[child].zombie_ns=now();atomic_store(&s->replacement_children[child].zombie,1);}

   }
  }else{
  int status;pid_t done=waitpid(s->replacement_children[child].pid,&status,WNOHANG);
  if(done==s->replacement_children[child].pid){
   if(!atomic_load(&s->replacement_children[child].kill_sent)||!WIFSIGNALED(status)||WTERMSIG(status)!=SIGKILL||atomic_load(&s->replacement_children[child].cleanup))return -ECHILD;
   uint64_t end=now();FILE *out=fopen(child?"/output/replacement-peer.csv":"/output/replacement-child.csv","w");if(!out)return -errno;
   fprintf(out,"pid,parent,pgrp,rounds,checks,exec_fd_closed,only_memory_fd,begin_ns,end_ns,termination_signal,cleanup_ran,reaped,zombie_seen_ns,reap_requested_ns,errors\n%d,%d,%d,%llu,%u,1,1,%llu,%llu,%d,0,1,%llu,%llu,0\n",done,getpid(),done,(unsigned long long)atomic_load(&s->replacement_children[child].rounds),atomic_load(&s->replacement_children[child].checks),(unsigned long long)s->replacement_children[child].begin_ns,(unsigned long long)end,WTERMSIG(status),(unsigned long long)s->replacement_children[child].zombie_ns,(unsigned long long)s->replacement_children[child].reap_request_ns);
   if(fclose(out))return -errno;atomic_store(&s->replacement_children[child].reaped,1);
  }else if(done<0)return -errno;
  }
 }
 return 0;
}
static int replacement_tick(struct shared *s,struct rt_cooperative_views *views,int compiled)
{
 for(unsigned child=0;child<2;child++){int error=replacement_child_tick(s,child);if(error)return error;}
 if(atomic_load(&s->replacement_closed))return 0;
 if(!atomic_load(&s->replacement_ready)){
  if(compiled){
   struct pollfd wait={.fd=views->channel-1,.events=POLLIN};int ready=poll(&wait,1,0);if(ready<0)return -errno;if(!ready)return 0;
   unsigned index=UINT_MAX;int error=rt_cooperative_receive(views,&index);if(error)return error;if(index!=2)return -EPROTO;
   if((error=rt_cooperative_begin(views,index)))return error;
  }else if(!atomic_load(&s->replacement_start))return 0;
  s->replacement_begin_ns=now();atomic_store(&s->replacement_ready,1);
 }
 if(atomic_load(&s->replacement_fork))for(unsigned child=0;child<2;child++)if(!s->replacement_children[child].pid){
  pid_t pid=fork();if(pid<0)return -errno;if(!pid)replacement_child_exec(s,child);s->replacement_children[child].pid=pid;
 }
 if(atomic_load(&s->replacement_stop)){
  if(compiled){int error=rt_cooperative_finish(views,0);if(!error)error=rt_cooperative_retire(views,2);if(!error)error=rt_cooperative_close(views);if(error)return error;}
  s->replacement_end_ns=now();FILE *out=fopen("/output/replacement-worker.csv","w");if(!out)return -errno;
  fprintf(out,"pid,rounds,checks,begin_ns,end_ns,errors\n%d,%llu,%u,%llu,%llu,0\n",getpid(),(unsigned long long)atomic_load(&s->replacement_rounds),s->replacement_checks,(unsigned long long)s->replacement_begin_ns,(unsigned long long)s->replacement_end_ns);
  if(fclose(out))return -errno;atomic_store(&s->replacement_closed,1);return 0;
 }
 s->replacement_checks=replacement_queries(s,atomic_load(&s->replacement_rounds));atomic_fetch_add(&s->replacement_rounds,1);return 0;
}
