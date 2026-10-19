#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <fcntl.h>
#include <sched.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#define SIZE (16UL<<20)
#define PAGES (SIZE/4096)
struct shared { uint64_t magic,pfn[2],jobs[2]; };
static unsigned checks,errors;
static void check(int value){++checks;errors+=!value;}
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))exit(20);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void io(int fd,void *p,size_t n,off_t at,int write_it){ssize_t rc=write_it?pwrite(fd,p,n,at):pread(fd,p,n,at);if(rc!=(ssize_t)n)exit(21);}
static uint64_t word(size_t index){return (uint64_t)index*0x9e3779b185ebca87ULL^0x72746d656d763031ULL;}
static void barrier(unsigned g,const char *phase,const char *tag){
 char mine[160],peer[160];snprintf(mine,sizeof(mine),"/tmp/residency-%s-%s-%u",phase,tag,g);snprintf(peer,sizeof(peer),"/tmp/residency-%s-%s-%u",phase,tag,1-g);
 int fd=open(mine,O_CREAT|O_EXCL|O_WRONLY,0600);if(fd<0)exit(22);close(fd);
 for(unsigned i=0;i<60000;++i){if(!access(peer,F_OK))return;usleep(1000);}exit(23);
}
static unsigned long locked_kb(void){
 FILE *f=fopen("/proc/self/status","r");if(!f)exit(24);char s[256];unsigned long n=~0UL;
 while(fgets(s,sizeof(s),f))if(sscanf(s,"VmLck: %lu kB",&n)==1)break;fclose(f);return n;
}
static uint64_t faults(void){struct rusage r;if(getrusage(RUSAGE_SELF,&r))exit(25);return r.ru_minflt;}
static uint64_t scan(volatile uint64_t *p,unsigned g,unsigned job){
 uint64_t sum=0;
 if(!g){for(size_t i=0;i<SIZE/8;i+=8)sum+=p[i];}
 else{sum=p[0];for(unsigned k=1;k<8;++k){size_t page=(job*17+k*509)%PAGES;sum+=p[page*512];}}
 return sum;
}
static uint64_t expected(unsigned g,unsigned job){
 uint64_t sum=0;if(!g){for(size_t i=0;i<SIZE/8;i+=8)sum+=word(i);}
 else{sum=word(0);for(unsigned k=1;k<8;++k)sum+=word(((job*17+k*509)%PAGES)*512);}return sum;
}
static unsigned present(int fd,void *address,uint64_t *first_pfn){
 uint64_t entries[PAGES];io(fd,entries,sizeof(entries),(uintptr_t)address/4096*8,0);unsigned n=0;
 for(unsigned i=0;i<PAGES;++i)n+=entries[i]>>63;*first_pfn=entries[0]&((1ULL<<55)-1);return n;
}
int main(int argc,char **argv){
 if(argc>=3&&!strcmp(argv[1],"launch")){
  int fd=memfd_create("rt-residency-file",0),meta=memfd_create("rt-residency-state",0);
  if(fd<0||meta<0||ftruncate(fd,SIZE)||ftruncate(meta,4096)||dup2(fd,200)<0||dup2(meta,201)<0)return 26;
  if(fd!=200&&fd!=201)close(fd);if(meta!=200&&meta!=201)close(meta);
  uint64_t *p=mmap(0,SIZE,PROT_READ|PROT_WRITE,MAP_SHARED,200,0);if(p==MAP_FAILED)return 27;
  for(size_t i=0;i<SIZE/8;++i)p[i]=word(i);if(munmap(p,SIZE))return 28;
  struct shared s={.magic=0x7274726573763031ULL};io(201,&s,sizeof(s),0,1);execvp(argv[2],argv+2);return 29;
 }
 if(argc!=8)return 2;
 unsigned g=atoi(argv[1]),stage=atoi(argv[3]),jobs0=atoi(argv[4]),jobs1=atoi(argv[5]);const char *phase=argv[2];
 unsigned eager=atoi(argv[6]),native=atoi(argv[7]),jobs=g?jobs1:jobs0;
 if(g>1||stage>15||!jobs||jobs>4096||eager>1||native>1)return 2;
 if(setpgid(0,0))return 30;
 cpu_set_t set;CPU_ZERO(&set);CPU_SET(g+1,&set);if(sched_setaffinity(0,sizeof(set),&set))return 31;
 struct rlimit limit={RLIM_INFINITY,RLIM_INFINITY};if(setrlimit(RLIMIT_MEMLOCK,&limit))return 32;
 struct stat st;if(fstat(200,&st))return 33;
 int pagemap=open("/proc/self/pagemap",O_RDONLY|O_CLOEXEC),kflags=open("/proc/kpageflags",O_RDONLY|O_CLOEXEC);if(pagemap<0||kflags<0)return 34;
 barrier(g,phase,"begin");void *p=mmap(0,SIZE,PROT_READ,MAP_SHARED,200,0);if(p==MAP_FAILED)return 35;
 long flag=native&&eager?0:1;
 check(!syscall(SYS_mlock2,p,SIZE,flag));check(locked_kb()==SIZE/1024);
 uint64_t first=0;unsigned before=present(pagemap,p,&first);check(eager?before==PAGES:before==0);
 check(scan(p,g,0)==expected(g,0));unsigned after=present(pagemap,p,&first);check(first>0&&after>0);
 io(201,&first,8,8+g*8,1);barrier(g,phase,"pinned");uint64_t peer=0;io(201,&peer,8,8+(1-g)*8,0);check(peer==first);
 uint64_t bits=0;io(kflags,&bits,8,first*8,0);check(bits&(1ULL<<18));
 /* Both aliases remain locked through the physical-sharing observation. */
 barrier(g,phase,"checked");check(!munmap(p,SIZE));check(locked_kb()==0);
 errno=0;check(syscall(SYS_mlock2,0,0,(long)8)==-1&&errno==EINVAL);
 char path[256];snprintf(path,sizeof(path),"/output/memory-%u-%s-jobs.csv",g,phase);FILE *table=fopen(path,"w");if(!table)return 36;
 fprintf(table,"job,elapsed_ns,minor_faults,digest,errors\n");barrier(g,phase,"go");uint64_t begin=now(),digest=0;
 for(unsigned j=0;j<jobs;++j){
  unsigned old_errors=errors;uint64_t t=now(),f=faults();p=mmap(0,SIZE,PROT_READ,MAP_SHARED,200,0);if(p==MAP_FAILED)return 37;
  check(!syscall(SYS_mlock2,p,SIZE,flag));uint64_t sum=scan(p,g,j);check(sum==expected(g,j));check(!munmap(p,SIZE));
  uint64_t delta=faults()-f;digest+=sum;fprintf(table,"%u,%llu,%llu,%llu,%u\n",j,(unsigned long long)(now()-t),(unsigned long long)delta,(unsigned long long)sum,errors-old_errors);
 }
 uint64_t end=now();fclose(table);check(locked_kb()==0);uint64_t total=(uint64_t)(stage+1)*jobs;io(201,&total,8,24+g*8,1);barrier(g,phase,"done");struct shared shared;io(201,&shared,sizeof(shared),0,0);
 check(shared.magic==0x7274726573763031ULL);check(shared.jobs[0]==(uint64_t)(stage+1)*jobs0);check(shared.jobs[1]==(uint64_t)(stage+1)*jobs1);
 snprintf(path,sizeof(path),"/output/memory-%u-%s-process.csv",g,phase);table=fopen(path,"w");if(!table)return 38;
 fprintf(table,"group,pid,pgrp,device,inode,pfn,bytes,eager,jobs,checks,errors,present_before,present_after,begin_ns,end_ns,digest\n%u,%d,%d,%llu,%llu,%llu,%lu,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu\n",g,getpid(),getpgrp(),(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,(unsigned long long)first,SIZE,eager,jobs,checks,errors,before,after,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)digest);fclose(table);
 printf("group,%u,phase,%s,jobs,%u,bytes,%lu,digest,%llu,errors,%u\n",g,phase,jobs,SIZE,(unsigned long long)digest,errors);return errors?39:0;
}
