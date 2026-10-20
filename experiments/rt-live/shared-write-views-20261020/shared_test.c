// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
static int shared_checked_exec(const char *,char *const []);
#define execv shared_checked_exec
#define main sqlite_nonroot_main
#include "../nonroot-views-20261020/sqlite_user.c"
#undef main
#undef execv
#define WINDOWS 192
#define INCREMENTS 256
struct window {_Atomic unsigned ready,done;_Atomic uint64_t count;};
struct shared {_Atomic unsigned owner[2],next[2];struct window windows[WINDOWS];};
_Static_assert(ATOMIC_INT_LOCK_FREE==2&&ATOMIC_LONG_LOCK_FREE==2,"shared test requires hardware atomics");
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int wait_bits(_Atomic unsigned *word,unsigned wanted)
{
 uint64_t deadline=now()+UINT64_C(10000000000);unsigned spins=0;
 while(atomic_load(word)!=wanted){if(!(++spins%1024)&&now()>deadline)return -1;__asm__ volatile("pause":::"memory");}
 return 0;
}
static struct shared *map_shared(int writable)
{
 int fd=open("/shared-writes",(writable?O_RDWR:O_RDONLY)|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 struct stat st;int bad=fstat(fd,&st)||st.st_size<16384||st.st_uid||st.st_gid!=603||(st.st_mode&0777)!=0660;
 void *p=bad?MAP_FAILED:mmap(NULL,16384,PROT_READ|(writable?PROT_WRITE:0),MAP_SHARED,fd,0);close(fd);return p;
}
static int shared_checked_exec(const char *path,char *const argv[])
{
 struct shared *state=map_shared(1),*alias=map_shared(1);if(state==MAP_FAILED||alias==MAP_FAILED)return -1;
 unsigned uid=getuid(),slot=2;
 for(unsigned i=0;i<2;i++){unsigned zero=0;if(atomic_compare_exchange_strong(&state->owner[i],&zero,uid)||zero==uid){slot=i;break;}}
 if(slot==2)return -1;
 unsigned sequence=atomic_fetch_add(&state->next[slot],1);if(sequence>=WINDOWS)return -1;
 struct window *w=&state->windows[sequence];atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return -1;
 for(unsigned i=0;i<INCREMENTS;i++)atomic_fetch_add(&w->count,1);
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&w->done,3))return -1;
 uint64_t observed=atomic_load(&alias->windows[sequence].count);int errors=observed!=2*INCREMENTS;
 int fd=open("/output/shared-writes.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(fd<0)return -1;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%d\n",sequence,slot,getpid(),getpgrp(),uid,(unsigned long long)observed,errors);
 int bad=n<0||(size_t)n>=sizeof(row)||write(fd,row,n)!=n;close(fd);
 if(munmap(alias,16384)||munmap(state,16384)||bad||errors){errno=EIO;return -1;}
 return execv(path,argv);
}
static int audit(void)
{
 struct shared *state=map_shared(0);if(state==MAP_FAILED)return 101;
 unsigned first=atomic_load(&state->owner[0]),second=atomic_load(&state->owner[1]);
 unsigned n=atomic_load(&state->next[0]);int errors=!first||!second||first==second||!n||n>WINDOWS||n!=atomic_load(&state->next[1]);uint64_t total=0;
 for(unsigned i=0;i<WINDOWS;i++){
  unsigned ready=atomic_load(&state->windows[i].ready),done=atomic_load(&state->windows[i].done);uint64_t count=atomic_load(&state->windows[i].count);
  if(i<n){errors+=ready!=3||done!=3||count!=2*INCREMENTS;total+=count;}else errors+=ready||done||count;
 }
 printf("windows,participants,increments,errors\n%u,2,%llu,%d\n",n,(unsigned long long)total,errors);
 if(munmap(state,16384))return 102;return errors?103:0;
}
int main(int argc,char **argv){return argc==2&&!strcmp(argv[1],"--audit")?audit():sqlite_nonroot_main(argc,argv);}
