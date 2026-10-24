// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static volatile sig_atomic_t caught;
static void handler(int signal){if(signal==SIGUSR1)caught++;}
struct fixture {int fd,error;ssize_t interrupted,received;atomic_uint tid,stage;unsigned char bytes[32];};
static void *reader(void *argument)
{
 struct fixture *state=argument;
 atomic_store(&state->tid,(unsigned)syscall(SYS_gettid));atomic_store_explicit(&state->stage,1,memory_order_release);
 errno=0;state->interrupted=read(state->fd,state->bytes+8,8);state->error=errno;
 atomic_store_explicit(&state->stage,2,memory_order_release);
 while(atomic_load_explicit(&state->stage,memory_order_acquire)!=3)sched_yield();
 state->received=read(state->fd,state->bytes+8,8);return NULL;
}
static int wait_stage(struct fixture *state,unsigned stage,int sleeping)
{
 struct timespec start,now;if(clock_gettime(CLOCK_MONOTONIC,&start))return 1;
 for(;;){
  if(atomic_load_explicit(&state->stage,memory_order_acquire)==stage){
   if(!sleeping)return 0;
   char path[96],text[512];snprintf(path,sizeof(path),"/proc/self/task/%u/stat",atomic_load(&state->tid));
   int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 1;ssize_t n=read(fd,text,sizeof(text)-1);int closed=close(fd);if(n<=0||closed)return 1;text[n]=0;
   char *end=strrchr(text,')');if(end&&end[1]==' '&&end[2]=='S')return 0;
  }
  if(clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec-start.tv_sec>5)return 1;sched_yield();
 }
}
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"wait state case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 struct sigaction action={.sa_handler=handler},saved;sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,&saved))return 1;
 puts("case,checks,errors,interrupted_errno,caught,read_bytes,empty_errno,eof");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;int pipefd[2];CHECK("create close-on-exec blocking pipe",pipe2(pipefd,O_CLOEXEC)==0);if(errors)return 2;
  int alias=fcntl(pipefd[1],F_DUPFD_CLOEXEC,3);CHECK("retain independent writer descriptor",alias>=0&&fcntl(alias,F_GETFD)==FD_CLOEXEC);if(errors)return 2;
  struct fixture state={.fd=pipefd[0]};memset(state.bytes,0xa5,sizeof(state.bytes));pthread_t thread;void *result=(void*)1;
  sig_atomic_t before=caught;CHECK("start reader with untouched output guards",pthread_create(&thread,NULL,reader,&state)==0);if(errors)return 3;
  CHECK("reader reaches sleeping kernel wait",wait_stage(&state,1,1)==0);CHECK("interrupt actual blocked read",pthread_kill(thread,SIGUSR1)==0);
  CHECK("reader publishes interrupted syscall",wait_stage(&state,2,0)==0);if(errors)return 4;
  unsigned char guard[32];memset(guard,0xa5,sizeof(guard));CHECK("EINTR leaves every output byte unchanged",state.interrupted==-1&&state.error==EINTR&&!memcmp(state.bytes,guard,sizeof(guard))&&caught-before==1);
  atomic_store_explicit(&state.stage,3,memory_order_release);CHECK("reader sleeps again on original queue",wait_stage(&state,3,1)==0);
  struct pollfd pollfd={.fd=pipefd[0],.events=POLLIN};CHECK("empty live pipe reports no readable data",poll(&pollfd,1,0)==0&&pollfd.revents==0);
  uint64_t value=UINT64_C(0x1234567800000000)+test;CHECK("wake reader with complete payload through alias",write(alias,&value,sizeof(value))==sizeof(value));
  CHECK("drain worker before reading output state",pthread_join(thread,&result)==0&&result==NULL);
  memcpy(guard+8,&value,sizeof(value));CHECK("restarted wait transfers bytes and preserves guards",state.received==8&&!memcmp(state.bytes,guard,sizeof(guard)));
  CHECK("descriptor flags survive signal and wakeup",fcntl(pipefd[0],F_GETFD)==FD_CLOEXEC&&fcntl(pipefd[1],F_GETFD)==FD_CLOEXEC&&fcntl(alias,F_GETFD)==FD_CLOEXEC);
  CHECK("enable nonblocking inspection on original reader",fcntl(pipefd[0],F_SETFL,O_NONBLOCK)==0);
  unsigned char byte=0x5a;errno=0;ssize_t n=read(pipefd[0],&byte,1);int empty_error=errno;CHECK("drained queue with live writers returns EAGAIN",n==-1&&empty_error==EAGAIN&&byte==0x5a);
  CHECK("close original writer while retaining alias",close(pipefd[1])==0);errno=0;n=read(pipefd[0],&byte,1);CHECK("writer alias postpones EOF",n==-1&&errno==EAGAIN&&byte==0x5a);
  CHECK("close final writer alias",close(alias)==0);CHECK("last writer close produces guarded EOF",read(pipefd[0],&byte,1)==0&&byte==0x5a);
  pollfd.revents=0;CHECK("empty queue reports hangup after final writer close",poll(&pollfd,1,0)==1&&pollfd.revents==POLLHUP);
  CHECK("close original reader",close(pipefd[0])==0);
  printf("%u,%u,%u,%d,1,8,%d,0\n",test,checks,errors,state.error,empty_error);if(errors)return 5;
 }
 return sigaction(SIGUSR1,&saved,NULL)?6:0;
}
