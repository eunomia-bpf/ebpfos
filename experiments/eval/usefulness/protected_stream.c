// SPDX-License-Identifier: GPL-2.0-only
// A continuous client stops only on its controller's explicit command.
#define main ev_pool_reference_main
#include "sodium_pool.c"
#undef main
#include "protected_stream.h"
#include <fcntl.h>
#include <sched.h>

static int access_checks(struct pool *p,FILE *out){
 return protect(p,0)||fault(p,0,0,0,out)||protect(p,1)||fault(p,0,0,1,out)||protect(p,2)||fault(p,0,0,2,out)||!equal(p)||protect(p,0)?-1:0;
}
static int update(struct pool *p,uint64_t t){
 if(protect(p,2))return -1;
 for(unsigned j=0;j<WORDS;++j){p->data[0][j]=p->data[0][j]*6364136223846793005ULL+t+j+1;p->expected[0][j]=p->expected[0][j]*6364136223846793005ULL+t+j+1;}
 return protect(p,0);
}
int main(int argc,char **argv){
 if(argc!=5)return 2;
 unsigned worker=(unsigned)atoi(argv[1]),is_locked=(unsigned)atoi(argv[4]);int commands=atoi(argv[2]),reports=atoi(argv[3]);
 if(worker>=4||is_locked>1)return 3;
 cpu_set_t set;CPU_ZERO(&set);CPU_SET(worker,&set);struct rlimit core={0,0};
 if(sched_setaffinity(0,sizeof(set),&set)||setrlimit(RLIMIT_CORE,&core)||prctl(PR_SET_NAME,"ev-stream-setup",0,0,0)||sodium_init()<0)return 4;
 char path[128];snprintf(path,sizeof(path),"/output/stream-%u-access.csv",worker);FILE *access=fopen(path,"w");if(!access)return 5;
 fputs("case,buffer,probe,signal,passed\n",access);
 snprintf(path,sizeof(path),"/output/stream-%u-blocks.csv",worker);FILE *blocks=fopen(path,"w");if(!blocks)return 5;
 fputs("first_update,last_update,begin_ns,end_ns,updates,total_pair_ns,maximum_pair_ns,maximum_begin_ns,maximum_end_ns,sample_begin_ns,sample_end_ns,sample_ns\n",blocks);
 snprintf(path,sizeof(path),"/output/stream-%u-cow.csv",worker);FILE *copies=fopen(path,"w");if(!copies)return 5;
 fputs("after_update,begin_ns,end_ns,data_ok\n",copies);
 struct pool pool={.n=1},*p=&pool;p->data[0]=sodium_malloc(sizeof(p->expected[0]));if(!p->data[0])return 6;
 if(!is_locked&&sodium_munlock(p->data[0],sizeof(p->expected[0])))return 7;
 for(unsigned j=0;j<WORDS;++j)p->data[0][j]=p->expected[0][j]=0x123456789abcdef0ULL+j;
 if(access_checks(p,access)||locked()!=(is_locked?4:0))return 8;
 for(unsigned t=0;t<4096;++t)if(update(p,t)||((t+1)%1024==0&&snapshot(p)))return 9;
 struct ev_stream_sample s={.phase=1,.worker=worker,.pid=(uint64_t)getpid(),.arena=(uintptr_t)p->data[0],.end_ns=ns(),.cow_checks=4,.locked_kb=locked(),.remaining=-1,.data_ok=1};
 if(ev_lifecycle_transfer(reports,&s,sizeof(s),1))return 10;
 char command;if(ev_lifecycle_transfer(commands,&command,1,0)||command!='g')return 11;
 if(fcntl(commands,F_SETFL,O_NONBLOCK))return 12;
 if(prctl(PR_SET_NAME,is_locked?"ev-exc-1":"ev-exc-3",0,0,0))return 13;
 s.phase=2;s.begin_ns=ns();s.end_ns=s.begin_ns;s.cpu_begin=sched_getcpu();
 if(ev_lifecycle_transfer(reports,&s,sizeof(s),1))return 14;
 for(;;){
  ssize_t n=read(commands,&command,1);if(n==1){if(command!='s')return 15;break;}if(n==0)return 16;if(errno!=EAGAIN&&errno!=EINTR)return 17;
  uint64_t first=s.updates+1,begin=0,end=0,total=0,maximum=0,max_begin=0,max_end=0,last_begin=0,last_end=0;
  for(unsigned i=0;i<64;++i){
   uint64_t start=ns();if(update(p,4096+s.updates))return 18;uint64_t stop=ns();++s.updates;
   if(!i)begin=start;end=stop;total+=stop-start;last_begin=start;last_end=stop;
   if(stop-start>maximum){maximum=stop-start;max_begin=start;max_end=stop;}
  }
  if(protect(p,1)||!equal(p)||protect(p,0))return 19;
  if(s.updates%1024==0){uint64_t start=ns();if(snapshot(p))return 20;++s.cow_checks;fprintf(copies,"%llu,%llu,%llu,1\n",(unsigned long long)s.updates,(unsigned long long)start,(unsigned long long)ns());}
  fprintf(blocks,"%llu,%llu,%llu,%llu,64,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",(unsigned long long)first,(unsigned long long)s.updates,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)total,(unsigned long long)maximum,(unsigned long long)max_begin,(unsigned long long)max_end,(unsigned long long)last_begin,(unsigned long long)last_end,(unsigned long long)(last_end-last_begin));
 }
 s.end_ns=ns();s.cpu_end=sched_getcpu();if(prctl(PR_SET_NAME,"ev-stream-final",0,0,0))return 21;
 if(snapshot(p)||access_checks(p,access))return 22;++s.cow_checks;
 s.checksum=1469598103934665603ULL;for(unsigned j=0;j<WORDS;++j)s.checksum=(s.checksum^p->expected[0][j])*1099511628211ULL;
 uintptr_t page=(uintptr_t)p->data[0]&~4095UL;sodium_free(p->data[0]);s.remaining=maps(page,4096);s.locked_kb=locked();s.phase=3;
 if(s.remaining||s.locked_kb||s.cpu_begin!=(int64_t)worker||s.cpu_end!=(int64_t)worker||fclose(access)||fclose(blocks)||fclose(copies))return 23;
 if(ev_lifecycle_transfer(reports,&s,sizeof(s),1))return 24;
 return 0;
}
