// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/futex.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
struct fixture {atomic_uint word,ready,value;unsigned expected;int error;};
static void*waiter(void*argument)
{struct fixture*c=argument;atomic_store_explicit(&c->ready,1,memory_order_release);if(syscall(SYS_futex,&c->word,FUTEX_LOCK_PI_PRIVATE,0,0,0,0)){c->error=1;return (void*)1;}if((atomic_load(&c->word)&FUTEX_TID_MASK)!=(unsigned)syscall(SYS_gettid))c->error=2;atomic_store(&c->value,c->expected);if(syscall(SYS_futex,&c->word,FUTEX_UNLOCK_PI_PRIVATE,0,0,0,0))c->error=3;return (void*)(uintptr_t)(c->error!=0);}
static int wait_contended(struct fixture*c)
{struct timespec start,now;if(clock_gettime(CLOCK_MONOTONIC,&start))return 1;for(;;){if(atomic_load_explicit(&c->ready,memory_order_acquire)&&(atomic_load(&c->word)&FUTEX_WAITERS))return 0;if(clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec-start.tv_sec>5)return 1;sched_yield();}}
int main(void)
{
 puts("case,initial_owner_matches,waiter_seen,value,final_word,child_error");
 for(unsigned i=0;i<64;i++){
  struct fixture c={.expected=100000+i};pthread_t thread;void*result=0;if(syscall(SYS_futex,&c.word,FUTEX_LOCK_PI_PRIVATE,0,0,0,0)){perror("initial PI lock");return 1;}unsigned initial=(atomic_load(&c.word)&FUTEX_TID_MASK)==(unsigned)syscall(SYS_gettid);
  int rc=pthread_create(&thread,0,waiter,&c);if(rc){fprintf(stderr,"PI thread %d\n",rc);return 1;}int waited=wait_contended(&c);int released=syscall(SYS_futex,&c.word,FUTEX_UNLOCK_PI_PRIVATE,0,0,0,0);int joined=pthread_join(thread,&result);
  unsigned value=atomic_load(&c.value),word=atomic_load(&c.word);if(!initial||waited||released||joined||result||value!=c.expected||word||c.error){fprintf(stderr,"PI case %u initial %u waited %d release %d join %d result %p value %u word %u error %d errno %d\n",i,initial,waited,released,joined,result,value,word,c.error,errno);return 1;}
  printf("%u,%u,1,%u,%u,%d\n",i,initial,value,word,c.error);
 }return 0;
}
