// SPDX-License-Identifier: GPL-2.0-only
// Pool-size controls for the existing ordinary VMA-policy proposal.
#define _GNU_SOURCE
#include <sodium.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum {WORDS=32,MAX_POOL=64,UPDATES=16384};
struct pool {uint64_t *data[MAX_POOL],expected[MAX_POOL][WORDS];unsigned n;};
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(90);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static int maps(uintptr_t area,size_t size){
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;
 char line[1024];unsigned long lo,hi;int count=0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&lo,&hi)==2&&(!area||(lo<area+size&&hi>area)))++count;
 int bad=ferror(f);if(fclose(f)||bad)return -1;return count;
}
static long locked(void){
 FILE *f=fopen("/proc/self/status","r");if(!f)return -1;char line[256];long n=-1;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"VmLck: %ld kB",&n)==1)break;
 if(fclose(f))return -1;return n;
}
static int protect(struct pool *p,unsigned mode){
 for(unsigned i=0;i<p->n;++i){int rc=mode==0?sodium_mprotect_noaccess(p->data[i]):mode==1?sodium_mprotect_readonly(p->data[i]):sodium_mprotect_readwrite(p->data[i]);if(rc)return -1;}return 0;
}
static int equal(struct pool *p){for(unsigned i=0;i<p->n;++i)if(sodium_memcmp(p->data[i],p->expected[i],sizeof(p->expected[i])))return 0;return 1;}
static int wait_ok(pid_t pid){int status=0;return waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&!WEXITSTATUS(status)?0:-1;}
static int snapshot(struct pool *p){
 if(protect(p,2))return -1;pid_t child=fork();if(child<0)return -1;
 if(!child){if(prctl(PR_SET_NAME,"ev-pool-copy",0,0,0)||!equal(p))_exit(1);for(unsigned i=0;i<p->n;++i)p->data[i][0]^=0x8000000000000000ULL;if(protect(p,0))_exit(2);_exit(0);}
 return wait_ok(child)||!equal(p)||protect(p,0)?-1:0;
}
static int fault(struct pool *p,unsigned case_id,unsigned index,unsigned which,FILE *out){
 pid_t child=fork();if(child<0)return -1;
 if(!child){if(prctl(PR_SET_NAME,"ev-pool-test",0,0,0))_exit(1);volatile unsigned char *q=(void *)p->data[index];if(which==1)q[0]^=1;else{volatile unsigned char v=q[which==2?sizeof(p->expected[index]):0];(void)v;}_exit(2);}
 int status=0;if(waitpid(child,&status,0)!=child)return -1;int signum=WIFSIGNALED(status)?WTERMSIG(status):0,okay=signum==SIGSEGV||signum==SIGBUS;
 fprintf(out,"%u,%u,%u,%d,%d\n",case_id,index,which,signum,okay);return okay?0:-1;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;struct rlimit core={0,0};if(setrlimit(RLIMIT_CORE,&core)||sodium_init()<0)return 3;
 char path[512],name[16];if(snprintf(path,sizeof(path),"%s-pool.csv",argv[1])>=(int)sizeof(path))return 4;
 FILE *out=fopen(path,"w");if(!out)return 5;
 if(snprintf(path,sizeof(path),"%s-access.csv",argv[1])>=(int)sizeof(path))return 4;
 FILE *access=fopen(path,"w");if(!access)return 5;
 fputs("case,buffer,probe,signal,passed\n",access);
 fputs("case,mode,pool_size,pid,updates,words_per_update,begin_ns,end_ns,duration_ns,ns_per_update,base_vmas,allocated_vmas,warm_vmas,timed_vmas,final_vmas,locked_kb,final_locked_kb,cow_checks,data_ok,remaining_user_page_vmas\n",out);
 const unsigned sizes[]={1,8,32,64};size_t page=(size_t)sysconf(_SC_PAGESIZE);if(page!=4096)return 6;
 for(unsigned mode=0;mode<2;++mode)for(unsigned k=0;k<4;++k){
  unsigned c=mode*4+k;struct pool pool={.n=sizes[k]},*p=&pool;
  if(prctl(PR_SET_NAME,"ev-pool-log",0,0,0))return 7;
  int base=maps(0,0);uintptr_t pages[MAX_POOL];
  for(unsigned i=0;i<p->n;++i){
   p->data[i]=sodium_malloc(sizeof(p->expected[i]));if(!p->data[i])return 8;
   if(mode&&sodium_munlock(p->data[i],sizeof(p->expected[i])))return 9;
   pages[i]=(uintptr_t)p->data[i]-((uintptr_t)p->data[i]%page);
   for(unsigned j=0;j<WORDS;++j)p->data[i][j]=p->expected[i][j]=0x123456789abcdef0ULL+i*131+j;
  }
  long lock=locked();if(lock!=(mode?0:(long)p->n*4))return 10;
  int allocated=maps(0,0);if(snapshot(p))return 11;int warm=maps(0,0);
  snprintf(name,sizeof(name),"ev-pool-%u",c);if(prctl(PR_SET_NAME,name,0,0,0))return 12;
  uint64_t begin=ns();
  for(unsigned t=0;t<UPDATES;++t){
   unsigned i=t%p->n;if(sodium_mprotect_readwrite(p->data[i]))return 13;
   for(unsigned j=0;j<WORDS;++j){p->data[i][j]=p->data[i][j]*6364136223846793005ULL+t+j+1;p->expected[i][j]=p->expected[i][j]*6364136223846793005ULL+t+j+1;}
   if(sodium_mprotect_noaccess(p->data[i]))return 14;
  }
  uint64_t end=ns();if(prctl(PR_SET_NAME,"ev-pool-log",0,0,0))return 12;int timed=maps(0,0);
  if(snapshot(p)||protect(p,1)||!equal(p)||protect(p,0))return 15;
  for(unsigned j=0;j<(p->n==1?1u:2u);++j){unsigned i=j?p->n-1:0;
   if(fault(p,c,i,0,access)||protect(p,1)||fault(p,c,i,1,access)||protect(p,2)||fault(p,c,i,2,access)||!equal(p)||protect(p,0))return 16;
  }
  for(unsigned i=0;i<p->n;++i)sodium_free(p->data[i]);
  int remaining=0;for(unsigned i=0;i<p->n;++i){int m=maps(pages[i],page);if(m<0)return 17;remaining+=m;}
  long final_lock=locked();if(remaining||final_lock)return 18;
  fprintf(out,"%u,%s,%u,%ld,%u,%u,%llu,%llu,%llu,%.3f,%d,%d,%d,%d,%d,%ld,%ld,2,1,%d\n",c,mode?"explicit-unlock":"default-locked",p->n,(long)getpid(),UPDATES,WORDS,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),(double)(end-begin)/UPDATES,base,allocated,warm,timed,maps(0,0),lock,final_lock,remaining);fflush(out);
 }
 if(fclose(out)||fclose(access))return 19;
 puts("EV_POOL_OK cases=8 updates=131072 cow_checks=16 access_faults=42 data_ok=1 user_pages_released=1");return 0;
}
