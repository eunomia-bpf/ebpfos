// SPDX-License-Identifier: GPL-2.0-only
/* Real BusyBox identity jobs, selected through the shared named task service. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static uint64_t now(void)
{
 struct timespec t;
 const char *clock=getenv("RT_MEASURE_CLOCK");
 clockid_t selected=clock&&!strcmp(clock,"CLOCK_MONOTONIC")?CLOCK_MONOTONIC:CLOCK_MONOTONIC_RAW;
 if(clock_gettime(selected,&t))abort();
 return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static int exchange(int fd,void *buffer,size_t bytes,int writing)
{
 char *p=buffer;
 while(bytes){
  ssize_t n=writing?write(fd,p,bytes):read(fd,p,bytes);
  if(n<0&&errno==EINTR)continue;
  if(n<=0)return -1;
  p+=n;bytes-=n;
 }
 return 0;
}
static int rendezvous(const char *phase,unsigned group)
{
 char path[256],peer[256];
 int mine=snprintf(path,sizeof(path),"/tmp/group-app-%s-%u",phase,group);
 int other=snprintf(peer,sizeof(peer),"/tmp/group-app-%s-%u",phase,1-group);
 if(mine<0||other<0||(size_t)mine>=sizeof(path)||(size_t)other>=sizeof(peer))return -1;
 int fd=open(path,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);
 if(fd<0||close(fd))return -1;
 uint64_t deadline=now()+120000000000ULL;
 while(access(peer,F_OK)){
  if(now()>deadline)return -1;
  struct timespec delay={0,1000000};nanosleep(&delay,NULL);
 }
 return 0;
}
static unsigned checks,errors;
static void check(const char *name,int okay)
{
 ++checks;if(!okay)++errors;
 printf("check,%s,%d\n",name,!!okay);
}
static void compatibility(unsigned count)
{
 gid_t *ids=calloc(count+1,sizeof(*ids));if(!ids)abort();
 check("count",syscall(SYS_getgroups,0,NULL)==count);
 errno=0;check("negative-size",syscall(SYS_getgroups,-1,NULL)==-1&&errno==EINVAL);
 errno=0;check("short-array",syscall(SYS_getgroups,count-1,ids)==-1&&errno==EINVAL);
 errno=0;check("invalid-address",syscall(SYS_getgroups,count,(void*)1)==-1&&errno==EFAULT);
 ids[count]=0x55aa;
 check("larger-array",syscall(SYS_getgroups,count+1,ids)==count&&ids[count]==0x55aa);
 int okay=1;for(unsigned i=0;i<count;++i)okay&=ids[i]==2*i+1;
 check("all-ordered-values",okay);free(ids);
 long page=sysconf(_SC_PAGESIZE);
 for(unsigned prefix=255;prefix<=256;++prefix){
  char *pages=mmap(NULL,page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(pages==MAP_FAILED||mprotect(pages+page,page,PROT_NONE))abort();
  gid_t *partial=(void*)(pages+page-prefix*sizeof(gid_t));
  errno=0;long result=syscall(SYS_getgroups,count,partial);
  okay=result==-1&&errno==EFAULT;
  for(unsigned i=0;i<prefix;++i)okay&=partial[i]==2*i+1;
  check(prefix&1?"odd-fault-prefix":"even-fault-prefix",okay);
  if(munmap(pages,page*2))abort();
 }
 /* Compare the complete writable byte prefix with native Linux, including
  * a fault inside a GID. Read unaligned IDs with memcpy, not a C dereference. */
 const unsigned byte_prefixes[]={1,2,3,31,32,33,1021,1022,1023};
 for(unsigned test=0;test<sizeof(byte_prefixes)/sizeof(byte_prefixes[0]);++test){
  unsigned prefix=byte_prefixes[test];
  char *pages=mmap(NULL,page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(pages==MAP_FAILED)abort();memset(pages,0xa5,page);
  if(mprotect(pages+page,page,PROT_NONE))abort();
  unsigned char *partial=(void*)(pages+page-prefix);
  errno=0;long result=syscall(SYS_getgroups,count,partial);int saved=errno;
  okay=result==-1&&saved==EFAULT;uint64_t hash=1469598103934665603ULL;
  for(unsigned i=0;i<prefix/sizeof(gid_t);++i){
   gid_t id;memcpy(&id,partial+i*sizeof(id),sizeof(id));okay&=id==2*i+1;
  }
  for(unsigned i=0;i<prefix;++i){hash^=partial[i];hash*=1099511628211ULL;}
  check("byte-fault-prefix",okay);
  printf("fault-prefix,%u,%ld,%d,%llu\n",prefix,result,saved,(unsigned long long)hash);
  if(munmap(pages,page*2))abort();
 }
}
struct job {pid_t child,pgid;uint64_t ns,digest;unsigned bytes,correct,allow,deny;};
static struct job identity_job(unsigned count,unsigned group)
{
 struct job value={};int output[2],identity[2];uint64_t begin=now();
 if(pipe2(output,O_CLOEXEC)||pipe2(identity,O_CLOEXEC))abort();
 pid_t child=fork();if(child<0)abort();
 if(!child){
  close(output[0]);close(identity[0]);
  pid_t process[2]={getpid(),getpgrp()};
  if(exchange(identity[1],process,sizeof(process),1)||dup2(output[1],STDOUT_FILENO)<0)_exit(120);
  close(identity[1]);close(output[1]);
  execl("/bin/busybox","busybox","id","-G",(char*)0);
  _exit(121);
 }
 close(output[1]);close(identity[1]);
 pid_t process[2];if(exchange(identity[0],process,sizeof(process),0))abort();close(identity[0]);
 size_t capacity=(size_t)(count+1)*16+32,length=0;char *buffer=malloc(capacity);if(!buffer)abort();
 while(length<capacity-1){
  ssize_t n=read(output[0],buffer+length,capacity-1-length);
  if(n<0&&errno==EINTR)continue;
  if(n<0)abort();if(!n)break;length+=n;
 }
 close(output[0]);buffer[length]=0;
 int status;if(waitpid(child,&status,0)!=child)abort();
 int okay=WIFEXITED(status)&&!WEXITSTATUS(status)&&process[0]==child&&process[1]==getpgrp();
 uint64_t digest=1469598103934665603ULL;
 for(size_t i=0;i<length;++i){digest^=(unsigned char)buffer[i];digest*=1099511628211ULL;}
 char *cursor=buffer;unsigned seen=0;int allowed=0,forbidden=0;
 while(*cursor){
  while(*cursor==' '||*cursor=='\n'||*cursor=='\t')++cursor;
  if(!*cursor)break;
  char *end;errno=0;unsigned long id=strtoul(cursor,&end,10);
  if(errno||end==cursor){okay=0;break;}
  okay&=seen<=count&&id==(seen?2*(seen-1)+1:0);
  allowed|=id==2*count-1;forbidden|=id==2*count;
  ++seen;cursor=end;
 }
 okay&=seen==count+1&&allowed&&!forbidden;
 /* The authorization client consumes the actual supplementary-group output;
  * the inventory client retains its complete byte digest. Both check every ID. */
 if(group==1)okay&=allowed&&!forbidden;
 value=(struct job){child,process[1],now()-begin,digest,length,!!okay,!!allowed,!forbidden};
 free(buffer);return value;
}
struct request {unsigned serial,gid;};
struct response {unsigned count,match,correct,reserved;uint64_t digest;};
static gid_t group_value(const void *ids,unsigned index)
{
 gid_t value;memcpy(&value,(const unsigned char*)ids+index*sizeof(value),sizeof(value));return value;
}
static uint64_t group_digest(const void *ids,unsigned count,int *okay)
{
 uint64_t value=1469598103934665603ULL;
 for(unsigned i=0;i<count;++i){
  gid_t id=group_value(ids,i);*okay&=id==2*i+1;value^=id;value*=1099511628211ULL;
 }
 return value;
}
static int latency_order(const void *left,const void *right)
{
 uint64_t a=*(const uint64_t*)left,b=*(const uint64_t*)right;
 return (a>b)-(a<b);
}
static int compact_measurement(void)
{
 const char *value=getenv("RT_MEASURE_COMPACT");
 return value&&!strcmp(value,"1");
}
/* Persistent inventory/authorization service. A client sends real requests over
 * pipes; the selected server refreshes credentials for every request. */
static uint64_t service_jobs(FILE *table,unsigned count,unsigned jobs,unsigned group,int wire)
{
 gid_t *ids=malloc(count*sizeof(*ids));if(!ids)abort();
 for(unsigned i=0;i<count;++i)ids[i]=2*i+1;
 int okay=1;uint64_t expected=group_digest(ids,count,&okay);
 /* Inventory uses an aligned count/serial header. Authorization uses a
  * packed one-byte record tag. Both send the complete credential vector;
  * the syscall writes directly into the outgoing record without a copy. */
 size_t header=group?1:8,wire_bytes=header+(size_t)count*sizeof(gid_t);
 unsigned char *record=wire?malloc(wire_bytes):NULL;if(wire&&!record)abort();
 int input[2],output[2];if(pipe2(input,O_CLOEXEC)||pipe2(output,O_CLOEXEC)||fflush(table))abort();
 fflush(stdout);pid_t child=fork();if(child<0)abort();
 if(!child){
  close(input[0]);close(output[1]);unsigned failed=0;
  int compact=compact_measurement();uint64_t *latencies=compact?calloc(jobs,sizeof(*latencies)):NULL;
  if(compact&&!latencies)_exit(125);
  uint64_t input_sum=0,decision_sum=0,response_digest=1469598103934665603ULL;
  for(unsigned i=0;i<jobs;++i){
   struct request request={i,group&&i%2?2*count:2*count-1};
   struct response response={};uint64_t first=now();
   if(exchange(input[1],&request,sizeof(request),1)||exchange(output[0],&response,sizeof(response),0))_exit(122);
   if(wire&&exchange(output[0],record,wire_bytes,0))_exit(124);
   unsigned match=request.gid&1;
   unsigned correct=response.correct&&response.count==count&&response.digest==expected&&response.match==match;
   if(wire){
    int valid=1;uint64_t digest=group_digest(record+header,count,&valid);unsigned found=0;
    for(unsigned j=0;j<count;++j)found|=group_value(record+header,j)==request.gid;
    if(group)valid&=record[0]==0x47;
    else{unsigned fields[2];memcpy(fields,record,sizeof(fields));valid&=fields[0]==count&&fields[1]==i;}
    correct&=valid&&digest==expected&&found==match&&response.reserved==i;
   }
   uint64_t last=now();failed+=!correct;
   if(compact){latencies[i]=last-first;input_sum+=request.gid;decision_sum+=response.match;
    response_digest^=response.digest;response_digest*=1099511628211ULL;
   }else fprintf(table,"%u,%d,%d,%llu,%zu,%llu,%u,%u,%u,%u,%u\n",i,getpid(),getpgrp(),
     (unsigned long long)(last-first),sizeof(response)+(wire?wire_bytes:0),(unsigned long long)response.digest,
     correct,response.match==match,response.digest==expected,request.gid,response.match);
  }
  if(compact){qsort(latencies,jobs,sizeof(*latencies),latency_order);
   fprintf(table,"%u,%d,%d,%zu,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",
    jobs,getpid(),getpgrp(),sizeof(struct response)+(wire?wire_bytes:0),jobs-failed,failed,
    (unsigned long long)input_sum,(unsigned long long)decision_sum,(unsigned long long)response_digest,
    (unsigned long long)latencies[0],(unsigned long long)latencies[jobs/2],
    (unsigned long long)latencies[(95*jobs+99)/100-1],(unsigned long long)latencies[(99*jobs+99)/100-1],(unsigned long long)latencies[jobs-1]);free(latencies);
  }
  if(fclose(table))_exit(123);close(input[1]);close(output[0]);free(record);free(ids);_exit(failed?1:0);
 }
 close(input[1]);close(output[0]);uint64_t digest=1469598103934665603ULL;
 for(unsigned i=0;i<jobs;++i){
  struct request request;
  if(exchange(input[0],&request,sizeof(request),0))abort();
  /* A missing/partial kernel copy must not pass on a previous good response. */
  void *destination=wire?(void*)(record+header):(void*)ids;
  memset(destination,0xa5,count*sizeof(*ids));
  okay=request.serial==i&&syscall(SYS_getgroups,count,destination)==count;
  struct response response={count,0,0,0,0};
  response.digest=group_digest(destination,count,&okay);
  for(unsigned j=0;j<count;++j)response.match|=group_value(destination,j)==request.gid;
  if(wire){
   response.reserved=i;
   if(group)record[0]=0x47;
   else{unsigned fields[2]={count,i};memcpy(record,fields,sizeof(fields));}
  }
  response.correct=!!okay;errors+=!okay;
  digest^=response.digest;digest*=1099511628211ULL;
  if(exchange(output[1],&response,sizeof(response),1))abort();
  if(wire&&exchange(output[1],record,wire_bytes,1))abort();
 }
 close(input[0]);close(output[1]);int status;
 if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))++errors;
 free(record);free(ids);return digest;
}
int main(int argc,char **argv)
{
 if(argc>=4&&!strcmp(argv[1],"launch")){
  unsigned count=strtoul(argv[2],NULL,10);if(count<257||count>65536)return 2;
  gid_t *ids=malloc(count*sizeof(*ids));if(!ids)return 2;
  for(unsigned i=0;i<count;++i)ids[i]=2*i+1;
  if(setgroups(count,ids)){perror("setgroups");return 2;}free(ids);
  execvp(argv[3],argv+3);perror("exec launch");return 2;
 }
 if(argc!=5&&!(argc==6&&(!strcmp(argv[5],"service")||!strcmp(argv[5],"wire"))))return 2;
 unsigned group=strtoul(argv[1],NULL,10),count=strtoul(argv[3],NULL,10),jobs=strtoul(argv[4],NULL,10);
 const char *phase=argv[2];if(group>1||count<257||count>65536||!jobs||jobs>32768)return 2;
 if(getpgrp()!=getpid()&&setpgid(0,0))return 2;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(group+1,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 2;
 compatibility(count);if(errors)return 1;
 for(unsigned i=0;i<4;++i)if(!identity_job(count,group).correct)return 1;
 if(rendezvous(phase,group))return 2;
 char path[256];snprintf(path,sizeof(path),"/output/app-%u-%s-jobs.csv",group,phase);
 FILE *table=fopen(path,"w");if(!table)return 2;
 if(argc==6&&compact_measurement())fprintf(table,"requests,child_pid,child_pgrp,bytes,correct,errors,input_gid_sum,decision_sum,response_digest,min_ns,median_ns,p95_ns,p99_ns,max_ns\n");
 else fprintf(table,"job,child_pid,child_pgrp,elapsed_ns,bytes,digest,correct,allow,deny,input_gid,decision\n");
 /* Optional generic spawn handshake. All compatibility work is complete;
  * the shared controller can now mutate its own view while this worker runs. */
 const char *ready=getenv("RT_WORKLOAD_READY_FD");
 if(ready){int fd=atoi(ready);int64_t pid=getpid();if(write(fd,&pid,sizeof(pid))!=sizeof(pid)||close(fd))return 2;unsetenv("RT_WORKLOAD_READY_FD");}
 uint64_t begin=now(),digest=1469598103934665603ULL;
 if(argc==6)digest=service_jobs(table,count,jobs,group,!strcmp(argv[5],"wire"));
 else for(unsigned i=0;i<jobs;++i){
   struct job value=identity_job(count,group);if(!value.correct)++errors;
   digest^=value.digest;digest*=1099511628211ULL;
   fprintf(table,"%u,%d,%d,%llu,%u,%llu,%u,%u,%u,%u,%u\n",i,value.child,value.pgid,
     (unsigned long long)value.ns,value.bytes,(unsigned long long)value.digest,value.correct,value.allow,value.deny,
     count*2-1,value.allow);
  }
 uint64_t end=now();if(fclose(table))return 2;
 snprintf(path,sizeof(path),"/output/app-%u-%s-process.csv",group,phase);table=fopen(path,"w");if(!table)return 2;
 fprintf(table,"group,pid,pgrp,begin_ns,end_ns,jobs,checks,errors\n%u,%d,%d,%llu,%llu,%u,%u,%u\n",
   group,getpid(),getpgrp(),(unsigned long long)begin,(unsigned long long)end,jobs,checks,errors);
 if(fclose(table))return 2;
 printf("application,%s,groups,%u,jobs,%u,digest,%llu,errors,%u\n",
    group?"membership-authorization":"group-inventory",count,jobs,(unsigned long long)digest,errors);
 return errors?1:0;
}
