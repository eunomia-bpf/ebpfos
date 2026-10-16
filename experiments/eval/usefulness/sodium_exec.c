// SPDX-License-Identifier: GPL-2.0-only
// Independent exec-started address spaces, using the retained public API helpers.
#define main ev_pool_reference_main
#include "sodium_pool.c"
#undef main
#include <errno.h>
#include <sched.h>

enum {WARM=4096};
struct result {unsigned worker;int cpu_begin,cpu_end;uint64_t begin,end,warm_begin,warm_end;};
static int transfer(int fd,void *buffer,size_t size,int sending){
 char *p=buffer;
 while(size){ssize_t n=sending?write(fd,p,size):read(fd,p,size);if(n<0&&errno==EINTR)continue;if(n<=0)return -1;p+=n;size-=(size_t)n;}
 return 0;
}
static int batch(struct pool *p,unsigned rounds,unsigned offset){
 for(unsigned t=0;t<rounds;++t){
  if(protect(p,2))return -1;
  for(unsigned j=0;j<WORDS;++j){p->data[0][j]=p->data[0][j]*6364136223846793005ULL+offset+t+j+1;p->expected[0][j]=p->expected[0][j]*6364136223846793005ULL+offset+t+j+1;}
  if(protect(p,0)||((t+1)%1024==0&&snapshot(p)))return -1;
 }
 return 0;
}
static int access_checks(struct pool *p,unsigned c,FILE *f){
 return protect(p,0)||fault(p,c,0,0,f)||protect(p,1)||fault(p,c,0,1,f)||protect(p,2)||fault(p,c,0,2,f)||!equal(p)||protect(p,0)?-1:0;
}
static int worker(const char *prefix,unsigned c,unsigned w,int ready,int start,int reports){
 cpu_set_t set;CPU_ZERO(&set);CPU_SET(w,&set);
 struct rlimit core={0,0};if(sched_setaffinity(0,sizeof(set),&set)||setrlimit(RLIMIT_CORE,&core)||prctl(PR_SET_NAME,"ev-exc-setup",0,0,0)||sodium_init()<0)return 10;
 char path[512];snprintf(path,sizeof(path),"%s-exec-access-%u-%u.csv",prefix,c,w);FILE *access=fopen(path,"w");if(!access)return 11;
 fputs("case,buffer,probe,signal,passed\n",access);
 struct pool pool={.n=1},*p=&pool;int base=maps(0,0);p->data[0]=sodium_malloc(sizeof(p->expected[0]));if(!p->data[0])return 12;
 if(c>=2&&sodium_munlock(p->data[0],sizeof(p->expected[0])))return 13;
 long lock=locked();if(lock!=(c>=2?0:4))return 14;
 uintptr_t page=(uintptr_t)p->data[0]&~4095UL;
 for(unsigned j=0;j<WORDS;++j)p->data[0][j]=p->expected[0][j]=0x123456789abcdef0ULL+j;
 int allocated=maps(0,0);if(access_checks(p,c,access))return 15;
 struct result r={.worker=w};r.warm_begin=ns();if(batch(p,WARM,0))return 16;r.warm_end=ns();int warm_maps=maps(0,0);
 char signal='r';if(transfer(ready,&signal,1,1)||close(ready)||transfer(start,&signal,1,0)||close(start))return 17;
 char name[16];snprintf(name,sizeof(name),"ev-exc-%u",c);if(prctl(PR_SET_NAME,name,0,0,0))return 18;
 r.cpu_begin=sched_getcpu();r.begin=ns();if(batch(p,UPDATES,WARM))return 19;r.end=ns();r.cpu_end=sched_getcpu();
 if(prctl(PR_SET_NAME,"ev-exc-report",0,0,0))return 20;
 int timed_maps=maps(0,0);if(snapshot(p)||access_checks(p,c,access)||fclose(access))return 21;
 sodium_free(p->data[0]);int remaining=maps(page,4096);long final_lock=locked();
 if(remaining||final_lock||r.cpu_begin!=(int)w||r.cpu_end!=(int)w)return 22;
 snprintf(path,sizeof(path),"%s-exec-worker-%u-%u.csv",prefix,c,w);FILE *out=fopen(path,"w");if(!out)return 23;
 fputs("case,mode,workers,worker,pid,cpu_begin,cpu_end,warm_updates,updates,warm_begin_ns,warm_end_ns,begin_ns,end_ns,duration_ns,ns_per_update,base_vmas,allocated_vmas,warm_vmas,timed_vmas,final_vmas,locked_kb,final_locked_kb,cow_checks,access_faults,data_ok,user_pages_remaining\n",out);
 fprintf(out,"%u,%s,%u,%u,%ld,%d,%d,%u,%u,%llu,%llu,%llu,%llu,%llu,%.3f,%d,%d,%d,%d,%d,%ld,%ld,21,6,1,%d\n",c,c>=2?"explicit-unlock":"default-locked",c%2?4:1,w,(long)getpid(),r.cpu_begin,r.cpu_end,WARM,UPDATES,(unsigned long long)r.warm_begin,(unsigned long long)r.warm_end,(unsigned long long)r.begin,(unsigned long long)r.end,(unsigned long long)(r.end-r.begin),(double)(r.end-r.begin)/UPDATES,base,allocated,warm_maps,timed_maps,maps(0,0),lock,final_lock,remaining);
 if(fclose(out)||transfer(reports,&r,sizeof(r),1)||close(reports))return 24;
 return 0;
}
int main(int argc,char **argv){
 if(argc==8&&!strcmp(argv[1],"--worker"))return worker(argv[2],(unsigned)atoi(argv[3]),(unsigned)atoi(argv[4]),atoi(argv[5]),atoi(argv[6]),atoi(argv[7]));
 if(argc!=2||strlen(argv[1])>350)return 2;
 char path[512];snprintf(path,sizeof(path),"%s-exec-cases.csv",argv[1]);FILE *out=fopen(path,"w");if(!out)return 3;
 fputs("case,mode,workers,begin_ns,end_ns,duration_ns,loop_begin_ns,loop_end_ns,warm_updates,updates,aggregate_ns_per_update,cow_checks,access_faults,allocations_freed\n",out);
 for(unsigned c=0;c<4;++c){
  uint64_t begin=ns();unsigned n=c%2?4:1;int ready[2],start[2],reports[2];if(pipe(ready)||pipe(start)||pipe(reports))return 4;
  pid_t children[4];
  for(unsigned w=0;w<n;++w){
   children[w]=fork();if(children[w]<0)return 5;
   if(!children[w]){
    close(ready[0]);close(start[1]);close(reports[0]);char cs[16],ws[16],rs[16],ss[16],os[16];
    snprintf(cs,sizeof(cs),"%u",c);snprintf(ws,sizeof(ws),"%u",w);snprintf(rs,sizeof(rs),"%d",ready[1]);snprintf(ss,sizeof(ss),"%d",start[0]);snprintf(os,sizeof(os),"%d",reports[1]);
    execl("/ld-linux-x86-64.so.2","ld-linux-x86-64.so.2","--library-path","/","/exec-bench","--worker",argv[1],cs,ws,rs,ss,os,(char*)0);_exit(127);
   }
  }
  close(ready[1]);close(start[0]);close(reports[1]);char tokens[4]={0};
  if(transfer(ready[0],tokens,n,0)||close(ready[0])||transfer(start[1],tokens,n,1)||close(start[1]))return 6;
  uint64_t lo=~0ULL,hi=0;unsigned seen=0;
  for(unsigned w=0;w<n;++w){struct result r;if(transfer(reports[0],&r,sizeof(r),0)||r.worker>=n||(seen&(1u<<r.worker)))return 7;seen|=1u<<r.worker;if(r.begin<lo)lo=r.begin;if(r.end>hi)hi=r.end;}
  close(reports[0]);for(unsigned w=0;w<n;++w)if(wait_ok(children[w]))return 8;
  uint64_t end=ns();fprintf(out,"%u,%s,%u,%llu,%llu,%llu,%llu,%llu,%u,%u,%.3f,%u,%u,%u\n",c,c>=2?"explicit-unlock":"default-locked",n,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),(unsigned long long)lo,(unsigned long long)hi,WARM*n,UPDATES*n,(double)(hi-lo)/(UPDATES*n),21*n,6*n,n);fflush(out);
 }
 if(fclose(out))return 9;
 puts("EV_EXEC_OK cases=4 workers=10 warm_updates=40960 updates=163840 cow_checks=210 access_faults=60 allocations_freed=10");return 0;
}
