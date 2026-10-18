// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <limits.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#define GROUPS 257
static unsigned errors,checks;
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))abort();return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static long query(int size,gid_t *ids){return syscall(SYS_getgroups,size,ids);}
static void check(const char *name,int okay){++checks;if(!okay)++errors;printf("%s,%d\n",name,!!okay);}
static int touch(const char *name){int fd=open(name,O_CREAT|O_WRONLY|O_CLOEXEC,0600);if(fd<0)return -1;return close(fd);}
static int rendezvous(const char *phase,unsigned group){char mine[160],peer[160];snprintf(mine,sizeof(mine),"/tmp/groups-%s-%u",phase,group);snprintf(peer,sizeof(peer),"/tmp/groups-%s-%u",phase,1-group);if(touch(mine))return -1;uint64_t limit=now()+10000000000ULL;while(access(peer,F_OK)){if(now()>limit)return -1;sched_yield();}return 0;}
int main(int argc,char **argv){
 if(argc>=3&&!strcmp(argv[1],"launch")){
  gid_t ids[GROUPS];for(unsigned i=0;i<GROUPS;++i)ids[i]=2*i+1;
  if(setgroups(GROUPS,ids)){perror("setgroups");return 2;}
  execvp(argv[2],argv+2);perror("exec launch");return 2;
 }
 if(argc!=3)return 2;unsigned group=strtoul(argv[1],0,10);const char *phase=argv[2];if(group>1)return 2;
 if(getpgrp()!=getpid()&&setpgid(0,0))return 2;
 gid_t ids[GROUPS+1];memset(ids,0,sizeof(ids));
 check("count",query(0,NULL)==GROUPS);
 errno=0;check("negative-size",query(-1,NULL)==-1&&errno==EINVAL);
 errno=0;check("short-array",query(GROUPS-1,ids)==-1&&errno==EINVAL);
 errno=0;check("invalid-address",query(GROUPS,(void*)1)==-1&&errno==EFAULT);
 ids[GROUPS]=0x55aa;check("larger-array",query(GROUPS+1,ids)==GROUPS&&ids[GROUPS]==0x55aa);
 int correct=1;for(unsigned i=0;i<GROUPS;++i)correct&=ids[i]==2*i+1;check("ordered-values",correct);
 long page=sysconf(_SC_PAGESIZE);char *pages=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(pages==MAP_FAILED)return 2;
 if(mprotect(pages+page,page,PROT_NONE))return 2;gid_t *partial=(void*)(pages+page-(GROUPS-1)*sizeof(gid_t));memset(partial,0,(GROUPS-1)*sizeof(gid_t));
 errno=0;check("fault-prefix-return",query(GROUPS,partial)==-1&&errno==EFAULT);correct=1;for(unsigned i=0;i<GROUPS-1;++i)correct&=partial[i]==2*i+1;check("fault-prefix-values",correct);
 if(munmap(pages,2*page))return 2;
 pages=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(pages==MAP_FAILED)return 2;
 if(mprotect(pages+page,page,PROT_NONE))return 2;partial=(void*)(pages+page-(GROUPS-2)*sizeof(gid_t));memset(partial,0,(GROUPS-2)*sizeof(gid_t));
 errno=0;check("odd-fault-prefix-return",query(GROUPS,partial)==-1&&errno==EFAULT);correct=1;for(unsigned i=0;i<GROUPS-2;++i)correct&=partial[i]==2*i+1;check("odd-fault-prefix-values",correct);
 if(munmap(pages,2*page))return 2;
 if(rendezvous(phase,group))return 2;
 char path[200];snprintf(path,sizeof(path),"/output/groups-%u-%s-times.csv",group,phase);FILE *timings=fopen(path,"w");if(!timings)return 2;fprintf(timings,"sample,ns,correct\n");
 uint64_t begin=now();
 for(unsigned sample=0;sample<544;++sample){
  uint64_t first=now();long result=query(GROUPS,ids);uint64_t last=now();correct=result==GROUPS;
  for(unsigned i=0;i<GROUPS;++i)correct&=ids[i]==2*i+1;
  if(!correct)++errors;
  if(sample>=32)fprintf(timings,"%u,%llu,%d\n",sample-32,(unsigned long long)(last-first),correct);
 }
 uint64_t end=now();fclose(timings);check("concurrent-queries",!errors);
 snprintf(path,sizeof(path),"/output/groups-%u-%s-process.csv",group,phase);FILE *process=fopen(path,"w");if(!process)return 2;
 fprintf(process,"group,pid,ppid,pgrp,begin_ns,end_ns,checks,errors\n%u,%d,%d,%d,%llu,%llu,%u,%u\n",group,getpid(),getppid(),getpgrp(),(unsigned long long)begin,(unsigned long long)end,checks,errors);fclose(process);
 if(errors)return 1;
 fflush(stdout);
 execl("/bin/busybox","busybox","id","-G",(char*)0);
 perror("exec BusyBox id");return 2;
}
