/* SPDX-License-Identifier: GPL-2.0-only */
/* Focused resolver faults inside the real UID-1000 process, before its normal
 * version requests. Every failed prepare must leave all existing VMAs alone. */
#include <sys/wait.h>
static volatile sig_atomic_t recovery_signals;
static void recovery_signal(int signal){(void)signal;recovery_signals++;}
static int recovery_apply(void *unused)
{(void)unused;apply_calls++;return 0;}
static void resolver_recovery(void)
{
 int descriptors[2],status;CHECK(!pipe(descriptors)&&!close(descriptors[0]));
 pid_t control=fork();CHECK(control>=0);
 if(!control){
  struct sigaction action={.sa_handler=SIG_DFL};sigemptyset(&action.sa_mask);sigaction(SIGPIPE,&action,NULL);
  sigset_t signal;sigemptyset(&signal);sigaddset(&signal,SIGPIPE);pthread_sigmask(SIG_UNBLOCK,&signal,NULL);
  char byte=0;ssize_t result=write(descriptors[1],&byte,1);_exit(result<0?98:99);
 }
 close(descriptors[1]);CHECK(waitpid(control,&status,0)==control&&WIFSIGNALED(status)&&WTERMSIG(status)==SIGPIPE);
 printf("recovery-old,%u,%d,%d\n",group,control,WTERMSIG(status));
 unsigned before_generation=0,before_program=describe(memory_id,&before_generation);
 for(unsigned test=0;test<6;test++){
  unsigned before=fd_count();int request[2],response[2],hold[2];CHECK(!pipe(request)&&!pipe(response)&&!pipe(hold));
  pid_t child=-1;
  if(test==1||test==2||test==3){
   child=fork();CHECK(child>=0);
   if(!child){
    close(request[1]);close(response[0]);close(hold[1]);
    struct rt_function_view_resolution_request wire;
    if(rt_function_view_transfer(request[0],&wire,sizeof(wire),0))_exit(2);
    struct rt_function_view_offer offer={getpid(),PP_PROCESS_VIEW_FD,0};
    if(test==1){
     if(rt_function_view_transfer(response[1],&offer,sizeof(offer.owner),1))_exit(3);
     _exit(0);
    }
    if(test==3){
     close(request[0]);
     if(rt_function_view_transfer(response[1],&offer,sizeof(offer),1))_exit(4);
    }
    if(test==2&&rt_function_view_transfer(response[1],&offer,sizeof(offer.owner),1))_exit(8);
    char release=0;
    if(rt_function_view_transfer(hold[0],&release,1,0)||release!='x')_exit(5);
    if(test==2){
     /* Deliberately queue a late reply after the client timed out. The
      * poisoned connection must refuse a retry without consuming it. */
     if(rt_function_view_transfer(response[1],((char *)&offer)+sizeof(offer.owner),sizeof(offer)-sizeof(offer.owner),1))_exit(6);
     if(rt_function_view_transfer(hold[0],&release,1,0)||release!='x')_exit(7);
    }
    _exit(0);
   }
  }
  close(request[0]);close(response[1]);close(hold[0]);
  sigset_t original,pipe_signal,pending,after;
  sigemptyset(&pipe_signal);sigaddset(&pipe_signal,SIGPIPE);CHECK(!pthread_sigmask(SIG_BLOCK,NULL,&original));
  struct sigaction old_action,action={.sa_handler=recovery_signal};sigemptyset(&action.sa_mask);
  if(test==4)CHECK(!pthread_sigmask(SIG_BLOCK,&pipe_signal,NULL)&&!raise(SIGPIPE));
  if(test==5)CHECK(!sigaction(SIGPIPE,&action,&old_action));
  CHECK(!pthread_sigmask(SIG_BLOCK,NULL,&after));int mask=sigismember(&after,SIGPIPE);
  CHECK(!sigpending(&pending));int was_pending=sigismember(&pending,SIGPIPE);
  CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,FD_CLOEXEC));apply_calls=0;
  struct rt_function_view_resolver resolver={.request_fd=request[1],.response_fd=response[0],
   .request={memory_id,1,90+test},.timeout_ms=test==2?50:2000};
  struct timespec start,end;CHECK(!clock_gettime(CLOCK_MONOTONIC,&start));
  errno=0;int result=rt_function_view_update_prepared(&owner,rt_function_view_resolve,&resolver,recovery_apply,NULL),error=errno;
  CHECK(!clock_gettime(CLOCK_MONOTONIC,&end));
  unsigned long long elapsed=(end.tv_sec-start.tv_sec)*1000000000LL+end.tv_nsec-start.tv_nsec;
  int expected_error=test==1?ECONNRESET:test==2?ETIMEDOUT:EPIPE;
  CHECK(result==-1&&error==expected_error&&resolver.failed==1&&!apply_calls);
  CHECK(!pthread_sigmask(SIG_BLOCK,NULL,&after)&&sigismember(&after,SIGPIPE)==mask&&!sigpending(&pending)&&
   sigismember(&pending,SIGPIPE)==was_pending&&!recovery_signals);
  if(test==2)CHECK(token(hold[1],'x',1));
  errno=0;CHECK(rt_function_view_update_prepared(&owner,rt_function_view_resolve,&resolver,recovery_apply,NULL)==-1&&errno==EPIPE&&!apply_calls);
  unsigned generation=0;CHECK(describe(memory_id,&generation)==before_program&&generation==before_generation&&
   fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==FD_CLOEXEC);
  for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
   struct pp_file_measure sample={.address=(unsigned long)maps[shared][kind]};CHECK(!ioctl(device,PP_FILE_MEASURE,&sample));
   CHECK(sample.result.calls==1024&&sample.result.sum==-EINVAL*1024);
   errno=0;CHECK(mprotect(maps[shared][kind]+4096,65536,PROT_READ)==-1&&errno==EINVAL);
  }
  if(test==4){const struct timespec zero={0,0};CHECK(sigtimedwait(&pipe_signal,NULL,&zero)==SIGPIPE);}
  if(test==5){struct sigaction current;CHECK(!sigaction(SIGPIPE,NULL,&current)&&current.sa_handler==recovery_signal&&!sigaction(SIGPIPE,&old_action,NULL));}
  CHECK(!pthread_sigmask(SIG_SETMASK,&original,NULL));
  if(test==2||test==3)CHECK(token(hold[1],'x',1));
  if(child>0)CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
  if(test==2){
   struct rt_function_view_offer late={.owner=child};
   CHECK(!rt_function_view_transfer(response[0],((char *)&late)+sizeof(late.owner),sizeof(late)-sizeof(late.owner),0)&&
    late.descriptor==PP_PROCESS_VIEW_FD&&!late.error);
  }
  close(request[1]);close(response[0]);close(hold[1]);CHECK(fd_count()==before);
  printf("recovery-fault,%u,%u,%d,%d,%u,%u,%u,%u,%u,4,4096,%llu\n",group,test,result,error,before_program,before_generation,apply_calls,mask,was_pending,elapsed);
 }
}
