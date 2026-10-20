// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#define PHASES 9
struct state {_Atomic unsigned phase,ack[2];};
struct result {unsigned group,errors;uint64_t rounds[PHASES],begin[PHASES],end[PHASES];};
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(30);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void pause_briefly(void){struct timespec t={0,100000};nanosleep(&t,NULL);}
static struct state *shared(int create)
{
 const char *name=create?"/tmp/rt-credential-traffic.new":"/tmp/rt-credential-traffic";
 int fd=open(name,O_RDWR|O_CLOEXEC|(create?O_CREAT|O_EXCL:0),0666);if(fd<0)return NULL;
 if(create&&ftruncate(fd,sizeof(struct state))){close(fd);return NULL;}
 struct state *state=mmap(NULL,sizeof(*state),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);if(state==MAP_FAILED)return NULL;
 if(create){atomic_init(&state->phase,(unsigned)-1);for(unsigned g=0;g<2;++g)atomic_init(&state->ack[g],(unsigned)-1);
  if(rename(name,"/tmp/rt-credential-traffic")){munmap(state,sizeof(*state));return NULL;}
 }return state;
}
static void run(unsigned group,int output,struct state *state)
{
 struct result result={.group=group};uint64_t start=now();
 uid_t real=2001+100*group,effective=2002+100*group,saved=2003+100*group;
 gid_t rg=3001+100*group,eg=3002+100*group,sg=3003+100*group;
 if(setresgid(rg,eg,sg)||setresuid(real,effective,saved))_exit(31);
 uid_t a,b,c;gid_t x,y,z;
 if(getresuid(&a,&b,&c)||getresgid(&x,&y,&z)||a!=real||b!=effective||c!=saved||x!=rg||y!=eg||z!=sg)_exit(32);
 do {
  unsigned phase=atomic_load(&state->phase);
  if(phase>=PHASES){pause_briefly();continue;}
  uint64_t begin=now();if(!result.rounds[phase])result.begin[phase]=begin;
  result.errors+=syscall(SYS_getuid)!=real;
  result.errors+=syscall(SYS_geteuid)!=effective;
  result.errors+=syscall(SYS_getgid)!=rg;
  result.errors+=syscall(SYS_getegid)!=eg;
  ++result.rounds[phase];result.end[phase]=now();atomic_store(&state->ack[group],phase);
  if(result.errors)break;
  if(now()-start>120000000000ULL)_exit(33);
 }while(access("/tmp/rt-background-stop",F_OK));
 if(write(output,&result,sizeof(result))!=sizeof(result))_exit(34);close(output);_exit(result.errors?35:0);
}
static int checkpoint(void)
{
 uint64_t start=now();struct state *state;
 while(!(state=shared(0))){if(now()-start>10000000000ULL)return 20;pause_briefly();}
 unsigned phase=atomic_fetch_add(&state->phase,1)+1;if(phase>=PHASES)return 21;
 while(atomic_load(&state->ack[0])!=phase||atomic_load(&state->ack[1])!=phase){if(now()-start>10000000000ULL)return 22;pause_briefly();}
 munmap(state,sizeof(*state));execl("/credential-workload","credential-workload",(char*)NULL);return 23;
}
int main(int argc,char **argv)
{
 if(argc==2&&!strcmp(argv[1],"checkpoint"))return checkpoint();
 umask(0);struct state *state=shared(1);if(!state)return 1;
 int channel[2];if(pipe(channel))return 2;pid_t children[2];
 for(unsigned group=0;group<2;++group){children[group]=fork();if(children[group]<0)return 3;if(!children[group]){close(channel[0]);run(group,channel[1],state);}}
 close(channel[1]);struct result results[2];
 for(unsigned i=0;i<2;++i){struct result r;size_t done=0;while(done<sizeof(r)){ssize_t n=read(channel[0],(char*)&r+done,sizeof(r)-done);if(n<0&&errno==EINTR)continue;if(n<=0)return 4;done+=n;}if(r.group>1)return 5;results[r.group]=r;}
 close(channel[0]);for(unsigned group=0;group<2;++group){int status=0;if(waitpid(children[group],&status,0)!=children[group]||!WIFEXITED(status)||WEXITSTATUS(status))return 6;}
 puts("group,phase,rounds,checks,begin_ns,end_ns,errors");for(unsigned g=0;g<2;++g)for(unsigned phase=0;phase<PHASES;++phase){struct result *r=results+g;printf("%u,%u,%llu,%llu,%llu,%llu,%u\n",g,phase,(unsigned long long)r->rounds[phase],(unsigned long long)(r->rounds[phase]*4),(unsigned long long)r->begin[phase],(unsigned long long)r->end[phase],r->errors);if(r->errors)return 7;}
 munmap(state,sizeof(*state));return 0;
}
