// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
#include <sys/personality.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <unistd.h>
struct result {unsigned checks,errors;int first_error;unsigned mode;};
#define CHILD_CHECK(x) do {result.checks++;if(!(x)){result.errors++;if(!result.first_error)result.first_error=errno?errno:-1;}}while(0)
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"process state case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
struct thread_state {unsigned checks,errors,original_personality;pid_t process;pthread_barrier_t gate;};
static int rendezvous(pthread_barrier_t *gate) {int rc=pthread_barrier_wait(gate);return rc==0||rc==PTHREAD_BARRIER_SERIAL_THREAD;}
static void *thread_state(void *opaque) {
 struct thread_state *s=opaque;
 #define THREAD_CHECK(x) do {s->checks++;if(!(x))s->errors++;}while(0)
 THREAD_CHECK(syscall(SYS_getpid)==s->process);THREAD_CHECK(syscall(SYS_gettid)!=s->process);
 THREAD_CHECK(umask(002)==077);THREAD_CHECK(umask(002)==002);
 THREAD_CHECK(personality(0xffffffffUL)==(int)s->original_personality);
 unsigned changed=s->original_personality^UNAME26;
 THREAD_CHECK(personality(changed)==(int)s->original_personality);THREAD_CHECK(personality(0xffffffffUL)==(int)changed);
 struct utsname identity={0};THREAD_CHECK(uname(&identity)==0);
 THREAD_CHECK((strncmp(identity.release,"2.6.",4)==0)==!!(changed&UNAME26));
 THREAD_CHECK(rendezvous(&s->gate));THREAD_CHECK(rendezvous(&s->gate));
 THREAD_CHECK(personality(s->original_personality)==(int)changed);
 #undef THREAD_CHECK
 return NULL;
}
static void child(int report,unsigned index,unsigned original_personality,int original_dumpable) {
 struct result result={0};char path[96];snprintf(path,sizeof(path),"/tmp/rt-state-child-%u",index);
 CHILD_CHECK(umask(002)==077);int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0777);CHILD_CHECK(fd>=0);
 struct stat state={0};CHILD_CHECK(fstat(fd,&state)==0);result.mode=state.st_mode&0777;CHILD_CHECK(result.mode==0775);
 CHILD_CHECK(unlink(path)==0);CHILD_CHECK(close(fd)==0);
 CHILD_CHECK(personality(0xffffffffUL)==(int)original_personality);
 unsigned changed=original_personality^UNAME26;CHILD_CHECK(personality(changed)==(int)original_personality);
 CHILD_CHECK(personality(0xffffffffUL)==(int)changed);struct utsname identity={0};CHILD_CHECK(uname(&identity)==0);
 CHILD_CHECK((strncmp(identity.release,"2.6.",4)==0)==!!(changed&UNAME26));
 CHILD_CHECK(personality(original_personality)==(int)changed);CHILD_CHECK(personality(0xffffffffUL)==(int)original_personality);
 CHILD_CHECK(prctl(PR_GET_DUMPABLE)==original_dumpable);CHILD_CHECK(prctl(PR_SET_DUMPABLE,0)==0);CHILD_CHECK(prctl(PR_GET_DUMPABLE)==0);
 CHILD_CHECK(prctl(PR_SET_DUMPABLE,1)==0);CHILD_CHECK(prctl(PR_GET_DUMPABLE)==1);
 errno=0;int rc=prctl(PR_SET_DUMPABLE,2),error=errno;CHILD_CHECK(rc==-1&&error==EINVAL);CHILD_CHECK(prctl(PR_GET_DUMPABLE)==1);
 static int clear_tid;CHILD_CHECK(syscall(SYS_set_tid_address,&clear_tid)==getpid());CHILD_CHECK(syscall(SYS_set_tid_address,NULL)==getpid());
 if(write(report,&result,sizeof(result))!=sizeof(result))_exit(2);
 _exit(result.errors?1:0);
}
int main(void) {
 puts("case,checks,errors,child_checks,child_errors,parent_mode,child_mode,parent_mask_preserved,parent_personality_preserved,parent_dumpable_preserved,thread_checks,shared_mask,private_personality");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;mode_t previous=umask(077);CHECK(umask(01777)==077);CHECK(umask(077)==0777);
  int original_personality=personality(0xffffffffUL);CHECK(original_personality>=0);int original_dumpable=prctl(PR_GET_DUMPABLE);CHECK(original_dumpable>=0);
  struct thread_state shared={.original_personality=original_personality,.process=syscall(SYS_getpid)};pthread_t worker;
  CHECK(pthread_barrier_init(&shared.gate,NULL,2)==0);CHECK(pthread_create(&worker,NULL,thread_state,&shared)==0);
  CHECK(rendezvous(&shared.gate));CHECK(personality(0xffffffffUL)==original_personality);CHECK(umask(002)==002);CHECK(rendezvous(&shared.gate));
  CHECK(pthread_join(worker,NULL)==0);CHECK(pthread_barrier_destroy(&shared.gate)==0);CHECK(shared.errors==0&&shared.checks==12);
  CHECK(umask(077)==002);CHECK(personality(0xffffffffUL)==original_personality);
  char path[96];snprintf(path,sizeof(path),"/tmp/rt-state-parent-%u",index);int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0777);CHECK(fd>=0);
  struct stat state={0};CHECK(fstat(fd,&state)==0);unsigned parent_mode=state.st_mode&0777;CHECK(parent_mode==0700);CHECK(unlink(path)==0);
  int report[2];CHECK(pipe(report)==0);pid_t pid=fork();CHECK(pid>=0);
  if(pid==0){close(report[0]);child(report[1],index,original_personality,original_dumpable);}
  CHECK(close(report[1])==0);struct result result;CHECK(read(report[0],&result,sizeof(result))==sizeof(result));
  if(result.errors)fprintf(stderr,"child state errors %u first errno %d\n",result.errors,result.first_error);
  CHECK(result.errors==0);int status;CHECK(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  CHECK(umask(077)==077);CHECK(personality(0xffffffffUL)==original_personality);CHECK(prctl(PR_GET_DUMPABLE)==original_dumpable);
  CHECK(umask(previous)==077);CHECK(close(fd)==0);CHECK(close(report[0])==0);
  printf("%u,%u,0,%u,%u,%u,%u,1,1,1,12,1,1\n",index,checks,result.checks,result.errors,parent_mode,result.mode);
 }
 return 0;
}
