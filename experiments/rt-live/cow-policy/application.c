/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <sched.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <openssl/sha.h>
#include "../../../runtime/link/include/cooperative_views.h"
#define SIZE (16UL<<20)
#define PAGES (SIZE/4096)
#define MAXJOBS 512
static char rendezvous[]="/tmp/rt-cow-XXXXXX";
static const char *output_directory="/output";
static const char *phases[]={"00-demand","01-eager","02-mixed","03-reverse","04-demand","05-mixed","06-eager","07-native"};
struct summary {uint64_t digest;unsigned jobs,errors;};
struct shared {uint64_t pfn[2];struct summary results[2][8];};
struct result {unsigned char digest[32];uint64_t faults,pfn;unsigned exclusive_before,exclusive_after;int errors;};
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))exit(90);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static uint64_t word(size_t n){return n*0x9e3779b185ebca87ULL^0x7274636f77616e31ULL;}
static int exact(int fd,void *data,size_t size,int writing){char *p=data;while(size){ssize_t n=writing?write(fd,p,size):read(fd,p,size);if(n<0&&errno==EINTR)continue;if(n<=0)return -1;p+=n;size-=n;}return 0;}
static unsigned long locked(void){FILE *f=fopen("/proc/self/status","r");char line[256];unsigned long n=~0UL;if(!f)exit(91);while(fgets(line,sizeof(line),f))if(sscanf(line,"VmLck: %lu kB",&n)==1)break;fclose(f);return n;}
static uint64_t fault_count(void){struct rusage r;if(getrusage(RUSAGE_SELF,&r))exit(92);return r.ru_minflt;}
static unsigned exclusive(void *base,uint64_t *first){uint64_t data[PAGES];int fd=open("/proc/self/pagemap",O_RDONLY|O_CLOEXEC);if(fd<0||pread(fd,data,sizeof(data),(uintptr_t)base/4096*8)!=sizeof(data))exit(93);close(fd);unsigned count=0;for(unsigned i=0;i<PAGES;++i)count+=(data[i]>>56)&1;*first=data[0]&((1ULL<<55)-1);return count;}
static void barrier(unsigned group,unsigned phase,const char *tag){char own[160],peer[160];snprintf(own,sizeof(own),"%s/%u-%s-%u",rendezvous,phase,tag,group);snprintf(peer,sizeof(peer),"%s/%u-%s-%u",rendezvous,phase,tag,1-group);int fd=open(own,O_CREAT|O_EXCL|O_WRONLY,0600);if(fd<0||close(fd))exit(94);for(unsigned n=0;n<120000;++n){if(!access(peer,F_OK))return;usleep(1000);}exit(95);}
static void hash_snapshot(void *base,unsigned group,unsigned job,unsigned char *digest){
 if(!group){for(unsigned i=0;i<PAGES;++i)((uint64_t*)base)[i*512]^=0x123456789abcdef0ULL;if(SHA256(base,SIZE,digest)!=digest)exit(98);}
 else{SHA256_CTX context;SHA256_Init(&context);for(unsigned i=0;i<8;++i)SHA256_Update(&context,(char*)base+((job*17+i*509)%PAGES)*4096,4096);SHA256_Final(digest,&context);}
}
static int job(void *base,unsigned group,unsigned number,int flag,const unsigned char *expected,int diagnostic,int output){
 struct result r={};uint64_t f=fault_count(),first=0;
 if(diagnostic)r.exclusive_before=exclusive(base,&first);
 if(syscall(SYS_mlock2,base,SIZE,flag))r.errors++;
 if(diagnostic){r.exclusive_after=exclusive(base,&r.pfn);if(locked()!=SIZE/1024)r.errors++;}
 hash_snapshot(base,group,number,r.digest);if(memcmp(r.digest,expected,32))r.errors++;
 for(unsigned i=0;i<PAGES;++i)if(((uint64_t*)base)[i*512]!=(word(i*512)^(group?0:0x123456789abcdef0ULL)))r.errors++;
 if(munlock(base,SIZE)||locked()!=0)r.errors++;
 r.faults=fault_count()-f;if(exact(output,&r,sizeof(r),1))return 96;return r.errors?97:0;
}
static int worker(void *base,struct shared *state,unsigned group,unsigned jobs,const unsigned char dense[32],const unsigned char sparse[MAXJOBS][32]){
 if(setpgid(0,0))return 30;cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(group+1,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 31;
 struct rlimit limit={RLIM_INFINITY,RLIM_INFINITY};if(setrlimit(RLIMIT_MEMLOCK,&limit))return 32;
 int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;struct rt_cooperative_views views={};
 if(compiled&&rt_cooperative_open(&views,"/task-manager.o"))return 33;
 uint64_t first=0;if(exclusive(base,&first)||!first)return 34;state->pfn[group]=first;
 barrier(group,0,"shared");if(state->pfn[0]!=state->pfn[1])return 35;
 char path[4096];if(snprintf(path,sizeof(path),"%s/jobs-%u.csv",output_directory,group)>=sizeof(path))return 36;FILE *table=fopen(path,"w");if(!table)return 36;
 fprintf(table,"phase,job,pid,elapsed_ns,minor_faults,digest,errors\n");
 if(snprintf(path,sizeof(path),"%s/process-%u.csv",output_directory,group)>=sizeof(path))return 36;FILE *process=fopen(path,"w");if(!process)return 36;
 fprintf(process,"phase,group,pid,pgrp,jobs,eager,errors,begin_ns,end_ns,digest,shared_pfn,probe_pfn,exclusive_before,exclusive_after\n");
 for(unsigned phase=0;phase<8;++phase){
  int target=phase==7?0:phase==0||phase==4?1:phase==1||phase==6?2:phase==3?(group?2:1):(group?1:2);
  int eager=target==2,flag=compiled?1:eager?0:1;
  if(compiled){if(rt_cooperative_begin(&views,target)||rt_cooperative_finish(&views,1))return 37;}
  barrier(group,phase,"probe");struct result probe={};
  for(int diagnostic=1;diagnostic>=0;--diagnostic){
   unsigned count=diagnostic?1:jobs;barrier(group,phase,diagnostic?"diagnostic":"timed");uint64_t begin=now(),sum=0;unsigned errors=0;
   for(unsigned j=0;j<count;++j){
    int pipefd[2];if(pipe(pipefd))return 38;uint64_t started=now();pid_t child=fork();if(child<0)return 39;
    if(!child){close(pipefd[0]);_exit(job(base,group,j,flag,group?sparse[j]:dense,diagnostic,pipefd[1]));}
    close(pipefd[1]);struct result r={};int status=0,read_error=exact(pipefd[0],&r,sizeof(r),0);close(pipefd[0]);
    if(waitpid(child,&status,0)!=child||status||read_error)return 40;
    uint64_t elapsed=now()-started,value=0;memcpy(&value,r.digest,sizeof(value));sum+=value+j;errors+=r.errors;
    if(diagnostic)probe=r;
    else fprintf(table,"%s,%u,%d,%llu,%llu,%llu,%d\n",phases[phase],j,child,(unsigned long long)elapsed,(unsigned long long)r.faults,(unsigned long long)value,r.errors);
    if(((uint64_t*)base)[0]!=word(0)||locked()!=0)return 41;
   }
   uint64_t end=now();if(!diagnostic){state->results[group][phase]=(struct summary){sum,count,errors};
    fprintf(process,"%s,%u,%d,%d,%u,%d,%u,%llu,%llu,%llu,%llu,%llu,%u,%u\n",phases[phase],group,getpid(),getpgrp(),count,eager,errors,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)sum,(unsigned long long)first,(unsigned long long)probe.pfn,probe.exclusive_before,probe.exclusive_after);fflush(process);fflush(table);
   }
  }
  if(probe.errors||probe.exclusive_before||(eager?probe.exclusive_after!=PAGES||probe.pfn==first:probe.exclusive_after||probe.pfn!=first))return 42;
  barrier(group,phase,"done");
 }
 if(compiled&&rt_cooperative_close(&views))return 43;
 fclose(table);fclose(process);return 0;
}
int main(int argc,char **argv){
 if(argc!=3&&argc!=4)return 2;if(argc==4)output_directory=argv[3];if(!mkdtemp(rendezvous))return 2;unsigned jobs[2]={atoi(argv[1]),atoi(argv[2])};if(!jobs[0]||!jobs[1]||jobs[0]>MAXJOBS||jobs[1]>MAXJOBS)return 2;
 uint64_t *base=mmap(0,SIZE,PROT_READ|PROT_WRITE,MAP_ANONYMOUS|MAP_PRIVATE,-1,0);struct shared *state=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_ANONYMOUS|MAP_SHARED,-1,0);
 if(base==MAP_FAILED||state==MAP_FAILED||sysconf(_SC_PAGESIZE)!=4096)return 3;
 for(size_t i=0;i<SIZE/8;++i)base[i]=word(i);
 unsigned char dense[32],sparse[MAXJOBS][32];
 for(unsigned j=0;j<jobs[1];++j)hash_snapshot(base,1,j,sparse[j]);
 hash_snapshot(base,0,0,dense);for(unsigned i=0;i<PAGES;++i)base[i*512]^=0x123456789abcdef0ULL;
 pid_t children[2];for(unsigned g=0;g<2;++g){children[g]=fork();if(children[g]<0)return 4;if(!children[g])_exit(worker(base,state,g,jobs[g],dense,sparse));}
 int failed=0;for(unsigned g=0;g<2;++g){int status=0;if(waitpid(children[g],&status,0)!=children[g]||status){fprintf(stderr,"worker %u wait_status %d\n",g,status);failed=1;}}
 if(failed)return 5;
 for(unsigned g=0;g<2;++g)for(unsigned p=0;p<8;++p){struct summary *r=&state->results[g][p];if(r->jobs!=jobs[g]||r->errors)return 6;printf("group,%u,phase,%s,jobs,%u,digest,%llu,errors,%u\n",g,phases[p],r->jobs,(unsigned long long)r->digest,r->errors);}
 if(munmap(base,SIZE)||munmap(state,4096))return 7;return 0;
}
