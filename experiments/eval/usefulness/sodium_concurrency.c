// SPDX-License-Identifier: GPL-2.0-only
// Reuse the existing C client's API, COW, access and mapping helpers.
#define main ev_pool_reference_main
#include "sodium_pool.c"
#undef main
#include <errno.h>
#include <pthread.h>
#include <semaphore.h>
#include <sched.h>
#include <sys/mman.h>

struct outcome {uint64_t begin,end;long locked_before,locked_after;int cpu_begin,cpu_end,error,remaining;};
struct group {sem_t ready,done,start[4],release[4];struct outcome out[4];};
struct argument {struct group *g;struct pool *p;unsigned worker,index,case_id;};
static int wait_sem(sem_t *s){int rc;do{rc=sem_wait(s);}while(rc&&errno==EINTR);return rc;}
static int prepare(struct pool *p,unsigned n,unsigned unlock){
 p->n=n;
 for(unsigned i=0;i<n;++i){p->data[i]=sodium_malloc(sizeof(p->expected[i]));if(!p->data[i])return -1;
  if(unlock&&sodium_munlock(p->data[i],sizeof(p->expected[i])))return -1;
  for(unsigned j=0;j<WORDS;++j)p->data[i][j]=p->expected[i][j]=0x123456789abcdef0ULL+i*131+j;
 }return snapshot(p);
}
static int finish(struct pool *p,unsigned c,FILE *access){
 if(snapshot(p))return -1;
 for(unsigned i=0;i<p->n;++i)if(fault(p,c,i,0,access)||protect(p,1)||fault(p,c,i,1,access)||protect(p,2)||fault(p,c,i,2,access)||!equal(p)||protect(p,0))return -1;
 uintptr_t pages[4];for(unsigned i=0;i<p->n;++i){pages[i]=(uintptr_t)p->data[i]&~4095UL;sodium_free(p->data[i]);}
 for(unsigned i=0;i<p->n;++i)if(maps(pages[i],4096))return -1;
 return locked()? -1:0;
}
static void *run_worker(void *opaque){
 struct argument *a=opaque;struct pool *p=a->p;struct outcome *r=&a->g->out[a->worker];unsigned i=a->index;cpu_set_t set;CPU_ZERO(&set);CPU_SET(a->worker,&set);
 if(sched_setaffinity(0,sizeof(set),&set))r->error=1;
 r->locked_before=locked();sem_post(&a->g->ready);if(wait_sem(&a->g->start[a->worker]))r->error=2;
 char name[16];snprintf(name,sizeof(name),"ev-mmc-%u",a->case_id);if(prctl(PR_SET_NAME,name,0,0,0))r->error=3;
 r->cpu_begin=sched_getcpu();r->begin=ns();
 for(unsigned t=0;t<UPDATES&&!r->error;++t){
  if(sodium_mprotect_readwrite(p->data[i])){r->error=4;break;}
  for(unsigned j=0;j<WORDS;++j){p->data[i][j]=p->data[i][j]*6364136223846793005ULL+t+j+1;p->expected[i][j]=p->expected[i][j]*6364136223846793005ULL+t+j+1;}
  if(sodium_mprotect_noaccess(p->data[i]))r->error=5;
 }
 r->end=ns();r->cpu_end=sched_getcpu();if(prctl(PR_SET_NAME,"ev-mmc-report",0,0,0))r->error=6;
 if(sodium_mprotect_readonly(p->data[i])||sodium_memcmp(p->data[i],p->expected[i],sizeof(p->expected[i]))||sodium_mprotect_noaccess(p->data[i]))r->error=7;
 sem_post(&a->g->done);if(wait_sem(&a->g->release[a->worker]))r->error=8;
 return 0;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 struct rlimit core={0,0};if(setrlimit(RLIMIT_CORE,&core)||sodium_init()<0)return 3;
 char path[512];snprintf(path,sizeof(path),"%s-concurrency.csv",argv[1]);FILE *out=fopen(path,"w");if(!out)return 4;
 fputs("case,mode,model,workers,worker,cpu_begin,cpu_end,begin_ns,end_ns,duration_ns,ns_per_update,updates,locked_kb,final_locked_kb,data_ok,user_pages_remaining\n",out);
 snprintf(path,sizeof(path),"%s-concurrency-cases.csv",argv[1]);FILE *cases=fopen(path,"w");if(!cases)return 4;
 fputs("case,mode,model,workers,begin_ns,end_ns,duration_ns,loop_begin_ns,loop_end_ns,updates,aggregate_ns_per_update,cow_children,cow_buffer_checks,access_faults,allocations_freed\n",cases);
 for(unsigned c=0;c<8;++c){
  unsigned unlock=c/4,threads=(c%4)/2,n=c%2?4:1;const char *mode=unlock?"explicit-unlock":"default-locked",*model=threads?"threads":"processes";
  if(prctl(PR_SET_NAME,"ev-mmc-parent",0,0,0))return 5;uint64_t begin=ns();
  struct group *g=mmap(0,sizeof(*g),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(g==MAP_FAILED)return 6;memset(g,0,sizeof(*g));
  if(sem_init(&g->ready,1,0)||sem_init(&g->done,1,0))return 7;
  struct pool p={};if(threads&&prepare(&p,n,unlock))return 8;
  struct argument args[4];pid_t children[4];pthread_t tids[4];
  for(unsigned w=0;w<n;++w){
   if(sem_init(&g->start[w],1,0)||sem_init(&g->release[w],1,0))return 7;
   args[w]=(struct argument){g,&p,w,w,c};
   if(threads){if(pthread_create(&tids[w],0,run_worker,&args[w]))return 9;}
   else{children[w]=fork();if(children[w]<0)return 10;
    if(!children[w]){struct pool own={};if(prepare(&own,1,unlock))_exit(11);struct argument a={g,&own,w,0,c};run_worker(&a);
     snprintf(path,sizeof(path),"%s-access-%u-%u.csv",argv[1],c,w);FILE *access=fopen(path,"w");if(!access)_exit(12);fputs("case,buffer,probe,signal,passed\n",access);
     if(g->out[w].error||finish(&own,c,access)||fclose(access))_exit(13);g->out[w].locked_after=locked();g->out[w].remaining=0;_exit(0);
    }
   }
  }
  for(unsigned w=0;w<n;++w)if(wait_sem(&g->ready))return 14;
  for(unsigned w=0;w<n;++w)if(sem_post(&g->start[w]))return 15;
  for(unsigned w=0;w<n;++w)if(wait_sem(&g->done))return 16;
  for(unsigned w=0;w<n;++w)if(sem_post(&g->release[w]))return 17;
  for(unsigned w=0;w<n;++w){
   if(threads){if(pthread_join(tids[w],0))return 18;}
   else{int status=0;if(waitpid(children[w],&status,0)!=children[w]||!WIFEXITED(status)||WEXITSTATUS(status))return 19;}
  }
  if(threads){snprintf(path,sizeof(path),"%s-access-%u-all.csv",argv[1],c);FILE *access=fopen(path,"w");if(!access)return 20;fputs("case,buffer,probe,signal,passed\n",access);
   if(finish(&p,c,access)||fclose(access))return 21;
  }
  uint64_t lo=~0ULL,hi=0;
  for(unsigned w=0;w<n;++w){
   struct outcome *r=&g->out[w];if(r->error||r->cpu_begin!=(int)w||r->cpu_end!=(int)w||r->locked_after||r->remaining||r->locked_before!=(unlock?0:(threads?n:1)*4L))return 22;
   if(r->begin<lo)lo=r->begin;if(r->end>hi)hi=r->end;
   fprintf(out,"%u,%s,%s,%u,%u,%d,%d,%llu,%llu,%llu,%.3f,%u,%ld,%ld,1,0\n",c,mode,model,n,w,r->cpu_begin,r->cpu_end,(unsigned long long)r->begin,(unsigned long long)r->end,(unsigned long long)(r->end-r->begin),(double)(r->end-r->begin)/UPDATES,UPDATES,r->locked_before,r->locked_after);
   sem_destroy(&g->start[w]);sem_destroy(&g->release[w]);
  }
  sem_destroy(&g->ready);sem_destroy(&g->done);if(munmap(g,sizeof(*g)))return 23;
  uint64_t end=ns();fprintf(cases,"%u,%s,%s,%u,%llu,%llu,%llu,%llu,%llu,%u,%.3f,%u,%u,%u,%u\n",c,mode,model,n,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),(unsigned long long)lo,(unsigned long long)hi,UPDATES*n,(double)(hi-lo)/(UPDATES*n),2*(threads?1:n),2*n,3*n,n);fflush(out);fflush(cases);
 }
 if(fclose(out)||fclose(cases))return 24;
 puts("EV_CONCURRENCY_OK cases=8 workers=20 updates=327680 cow_children=28 cow_buffer_checks=40 access_faults=60 allocations_freed=20");return 0;
}
