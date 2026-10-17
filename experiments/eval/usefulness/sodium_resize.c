// SPDX-License-Identifier: GPL-2.0-only
// Retain live buffers while a real libsodium client grows and shrinks its pool.
#define main ev_prior_pool_main
#include "sodium_pool.c"
#undef main

int main(int argc,char **argv){
 if(argc!=2)return 2;struct rlimit core={0,0};
 if(setrlimit(RLIMIT_CORE,&core)||sodium_init()<0)return 3;
 char path[512],name[16];
 if(snprintf(path,sizeof(path),"%s-resize.csv",argv[1])>=(int)sizeof(path))return 4;
 FILE *out=fopen(path,"w");if(!out)return 5;
 if(snprintf(path,sizeof(path),"%s-access.csv",argv[1])>=(int)sizeof(path))return 4;
 FILE *access=fopen(path,"w");if(!access)return 5;
 if(snprintf(path,sizeof(path),"%s-cleanup.csv",argv[1])>=(int)sizeof(path))return 4;
 FILE *cleanup=fopen(path,"w");if(!cleanup)return 5;
 fputs("case,buffer,probe,signal,passed\n",access);
 fputs("mode,pid,created,freed,remaining_user_page_vmas,final_locked_kb,base_vmas,final_vmas,data_ok\n",cleanup);
 fputs("case,mode,step,pool_size,pid,updates,words_per_update,begin_ns,end_ns,duration_ns,ns_per_update,base_vmas,allocated_vmas,warm_vmas,timed_vmas,locked_kb,created,freed,cow_checks,data_ok,first_address,first_checksum\n",out);
 const unsigned sizes[]={1,8,32,64,8,1};size_t page=(size_t)sysconf(_SC_PAGESIZE);
 if(page!=4096)return 6;
 for(unsigned mode=0;mode<2;++mode){
  struct pool pool={0},*p=&pool;uintptr_t pages[MAX_POOL]={0};unsigned created=0,freed=0;
  if(prctl(PR_SET_NAME,"ev-resize-log",0,0,0))return 7;int base=maps(0,0);
  for(unsigned step=0;step<sizeof(sizes)/sizeof(sizes[0]);++step){
   unsigned c=mode*6+step,before=p->n;
   if(prctl(PR_SET_NAME,"ev-resize-log",0,0,0)||protect(p,1)||!equal(p))return 8;
   while(p->n>sizes[step]){unsigned i=--p->n;sodium_free(p->data[i]);++freed;
    if(maps(pages[i],page)!=0)return 9;}
   while(p->n<sizes[step]){unsigned i=p->n++;p->data[i]=sodium_malloc(sizeof(p->expected[i]));
    if(!p->data[i]||(mode&&sodium_munlock(p->data[i],sizeof(p->expected[i]))))return 10;
    pages[i]=(uintptr_t)p->data[i]-((uintptr_t)p->data[i]%page);++created;
    for(unsigned j=0;j<WORDS;++j)p->data[i][j]=p->expected[i][j]=0x123456789abcdef0ULL+i*131+j;}
   if(!equal(p))return 11;
   long lock=locked();if(lock!=(mode?0:(long)p->n*4))return 12;
   int allocated=maps(0,0);if(snapshot(p))return 13;int warm=maps(0,0);
   snprintf(name,sizeof(name),"ev-dyn-%c",'a'+c);if(prctl(PR_SET_NAME,name,0,0,0))return 14;
   uint64_t begin=ns();
   for(unsigned t=0;t<UPDATES;++t){unsigned i=t%p->n;
    if(sodium_mprotect_readwrite(p->data[i]))return 15;
    for(unsigned j=0;j<WORDS;++j){p->data[i][j]=p->data[i][j]*6364136223846793005ULL+t+j+1;p->expected[i][j]=p->expected[i][j]*6364136223846793005ULL+t+j+1;}
    if(sodium_mprotect_noaccess(p->data[i]))return 16;}
   uint64_t end=ns();if(prctl(PR_SET_NAME,"ev-resize-log",0,0,0))return 14;
   int timed=maps(0,0);if(snapshot(p)||protect(p,1)||!equal(p))return 17;
   uint64_t checksum=0;for(unsigned j=0;j<WORDS;++j)checksum^=p->data[0][j];
   if(protect(p,0))return 18;
   for(unsigned j=0;j<(p->n==1?1u:2u);++j){unsigned i=j?p->n-1:0;
    if(fault(p,c,i,0,access)||protect(p,1)||fault(p,c,i,1,access)||protect(p,2)||fault(p,c,i,2,access)||!equal(p)||protect(p,0))return 19;}
   fprintf(out,"%u,%s,%u,%u,%ld,%u,%u,%llu,%llu,%llu,%.3f,%d,%d,%d,%d,%ld,%u,%u,2,1,%llu,%llu\n",c,mode?"explicit-unlock":"default-locked",step,p->n,(long)getpid(),UPDATES,WORDS,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),(double)(end-begin)/UPDATES,base,allocated,warm,timed,lock,p->n>before?p->n-before:0,before>p->n?before-p->n:0,(unsigned long long)(uintptr_t)p->data[0],(unsigned long long)checksum);fflush(out);
  }
  unsigned remaining=p->n;while(p->n){sodium_free(p->data[--p->n]);++freed;}
  int mapped=0;for(unsigned i=0;i<MAX_POOL;++i){int n=maps(pages[i],page);if(n<0)return 20;mapped+=n;}
  long final_lock=locked();if(mapped||final_lock||created!=64||freed!=64||remaining!=1)return 21;
  fprintf(cleanup,"%s,%ld,%u,%u,%d,%ld,%d,%d,1\n",mode?"explicit-unlock":"default-locked",(long)getpid(),created,freed,mapped,final_lock,base,maps(0,0));fflush(cleanup);
 }
 if(fclose(out)||fclose(access)||fclose(cleanup))return 22;
 puts("EV_RESIZE_OK cases=12 updates=196608 cow_checks=24 access_faults=60 allocations_freed=128 data_ok=1");return 0;
}
