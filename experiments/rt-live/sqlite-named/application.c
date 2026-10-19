// SPDX-License-Identifier: GPL-2.0-only
/* Ordinary SQLite clients; cold capability selection uses the shared runtime. */
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <pthread.h>
#include <sqlite3.h>
#include "../../../runtime/include/cooperative_views.h"

#define ROWS 16384U
static const char *cells[]={"native","unchanged","eager","per-process","reverse"};
struct sample {uint64_t begin,end,checksum;long faults;unsigned queries,errors;int cpu;};
struct shared {struct sample result[2];unsigned sequence,cell,block;};
struct channel {int command[2],start[2],report[2];};
static pthread_barrier_t *worker_boundary;
static int boundary(void){int rc=pthread_barrier_wait(worker_boundary);return rc&&rc!=PTHREAD_BARRIER_SERIAL_THREAD;}
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(80);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int token(int fd,char value){ssize_t n;do{n=write(fd,&value,1);}while(n<0&&errno==EINTR);return n!=1;}
static int receive(int fd,char *value){ssize_t n;do{n=read(fd,value,1);}while(n<0&&errno==EINTR);return n!=1;}
static int expect(int fd,char value){char actual;return receive(fd,&actual)||actual!=value;}
static int file_hash(const char *path){pid_t child=fork();if(child<0)return 1;if(!child){int fd=open(path,O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(127);close(fd);execl("/bin/busybox","busybox","sha256sum","/shared.db",NULL);_exit(127);}int status=0;return waitpid(child,&status,0)!=child||status;}
static int choose(struct rt_cooperative_views *views,unsigned version,int compiled){return compiled?(rt_cooperative_begin(views,version)||rt_cooperative_finish(views,1)):0;}
static sqlite3 *open_database(int fd){
 char uri[128];snprintf(uri,sizeof(uri),"file:/proc/self/fd/%d?immutable=1",fd);sqlite3 *db=NULL;
 if(sqlite3_open_v2(uri,&db,SQLITE_OPEN_READONLY|SQLITE_OPEN_URI,"unix-none")!=SQLITE_OK){if(db)sqlite3_close(db);return NULL;}
 if(sqlite3_exec(db,"PRAGMA cache_size=-64; PRAGMA mmap_size=1073741824;",NULL,NULL,NULL)!=SQLITE_OK){sqlite3_close(db);return NULL;}
 return db;
}
static int query(sqlite3 *db,unsigned group,unsigned key,uint64_t *checksum){
 sqlite3_stmt *statement=NULL;int errors=0;
 if(sqlite3_prepare_v2(db,group?"SELECT v FROM data WHERE id=?1":"SELECT sum(v),count(*) FROM data",-1,&statement,NULL)!=SQLITE_OK)return 1;
 if(group&&sqlite3_bind_int(statement,1,key)!=SQLITE_OK)errors++;
 if(sqlite3_step(statement)!=SQLITE_ROW)errors++;
 else{sqlite3_int64 value=sqlite3_column_int64(statement,0);uint64_t wanted=group?(uint64_t)key*17+3:(uint64_t)ROWS*(ROWS-1)/2*17+(uint64_t)ROWS*3;
  errors+=value!=(sqlite3_int64)wanted;if(!group)errors+=sqlite3_column_int64(statement,1)!=ROWS;*checksum+=(uint64_t)value;}
 errors+=sqlite3_step(statement)!=SQLITE_DONE;errors+=sqlite3_finalize(statement)!=SQLITE_OK;return errors;
}
static struct sample application(unsigned group,unsigned units,int fd){
 struct sample result={};struct rusage before,after;if(getrusage(RUSAGE_SELF,&before))_exit(81);
 result.cpu=sched_getcpu();result.begin=now();
 for(unsigned i=0;i<units;++i){sqlite3 *db=open_database(fd);if(!db){result.errors++;break;}
  result.errors+=query(db,group,(i*7919U+37U)%ROWS,&result.checksum);result.errors+=sqlite3_close(db)!=SQLITE_OK;result.queries++;}
 result.end=now();result.errors+=sched_getcpu()!=result.cpu;if(getrusage(RUSAGE_SELF,&after))_exit(81);result.faults=after.ru_minflt-before.ru_minflt;return result;
}
static int controls(unsigned group,int backing,struct rt_cooperative_views *views,int compiled){
 char path[128];snprintf(path,sizeof(path),"/output/checks-%u.csv",group);FILE *out=fopen(path,"w");if(!out)return 82;
 fprintf(out,"group,version,check,errors\n");int errors=0;unsigned char expected[8192];
 if(pread(backing,expected,sizeof(expected),4096)!=sizeof(expected))return 83;
 struct stat inherited,named;if(fstat(backing,&inherited)||stat("/shared.db",&named))return 83;
 char object_path[128];snprintf(object_path,sizeof(object_path),"/output/object-%u.csv",group);FILE *object=fopen(object_path,"w");if(!object)return 83;fprintf(object,"group,device,inode,bytes,access\n%u,%llu,%llu,%llu,%d\n",group,(unsigned long long)inherited.st_dev,(unsigned long long)inherited.st_ino,(unsigned long long)inherited.st_size,fcntl(backing,F_GETFL)&O_ACCMODE);fclose(object);
 fprintf(out,"%u,0,same-inode,%d\n",group,inherited.st_ino!=named.st_ino||inherited.st_dev!=named.st_dev);
 errors+=inherited.st_ino!=named.st_ino||inherited.st_dev!=named.st_dev;
 for(unsigned v=0;v<3;++v){
  if(choose(views,v,compiled))return 84;
  void *alias=(void*)syscall(SYS_mmap,0UL,(unsigned long)sizeof(expected),(unsigned long)PROT_READ,(unsigned long)MAP_SHARED,(unsigned long)backing,4096UL);int bad=alias==MAP_FAILED||memcmp(alias,expected,sizeof(expected));
  fprintf(out,"%u,%u,nonzero-file-offset,%d\n",group,v,bad);errors+=bad;
  errno=0;void *invalid=(void*)syscall(SYS_mmap,0UL,4096UL,(unsigned long)PROT_READ,(unsigned long)MAP_SHARED,(unsigned long)backing,1UL);bad=invalid!=MAP_FAILED||errno!=EINVAL;
  if(invalid!=MAP_FAILED)munmap(invalid,4096);fprintf(out,"%u,%u,unaligned-offset,%d\n",group,v,bad);errors+=bad;
  errno=0;invalid=(void*)syscall(SYS_mmap,0UL,4096UL,(unsigned long)PROT_READ,(unsigned long)MAP_SHARED,~0UL,0UL);bad=invalid!=MAP_FAILED||errno!=EBADF;
  if(invalid!=MAP_FAILED)munmap(invalid,4096);fprintf(out,"%u,%u,invalid-file,%d\n",group,v,bad);errors+=bad;
  errno=0;invalid=(void*)syscall(SYS_mmap,0UL,0UL,(unsigned long)PROT_READ,(unsigned long)MAP_SHARED,(unsigned long)backing,0UL);bad=invalid!=MAP_FAILED||errno!=EINVAL;
  fprintf(out,"%u,%u,zero-length,%d\n",group,v,bad);errors+=bad;
  sqlite3 *db=open_database(backing);uint64_t sum=0;bad=!db||(db&&query(db,group,37,&sum));
  if(choose(views,(v+1)%3,compiled))return 84;
  bad|=alias==MAP_FAILED||(alias!=MAP_FAILED&&memcmp(alias,expected,sizeof(expected)));
  if(db){bad|=query(db,group,37,&sum);bad|=sqlite3_close(db)!=SQLITE_OK;}
  if(alias!=MAP_FAILED)bad|=munmap(alias,sizeof(expected))!=0;
  fprintf(out,"%u,%u,live-alias-and-connection-after-switch,%d\n",group,v,bad);errors+=bad;
 }
 if(choose(views,0,compiled))return 84;fclose(out);return errors;
}
static int worker(unsigned group,int backing,struct shared *state,struct channel *channels,int compiled){
 if(setpgid(0,0))return 85;
 for(unsigned g=0;g<2;++g){close(channels[g].command[1]);close(channels[g].start[1]);close(channels[g].report[0]);if(g!=group){close(channels[g].command[0]);close(channels[g].start[0]);close(channels[g].report[1]);}}
 struct channel *channel=&channels[group];struct rt_cooperative_views views={};
 if(compiled&&rt_cooperative_open(&views,"/task-manager.o"))return 86;
 int errors=controls(group,backing,&views,compiled);if(errors)return 87;
 struct sample warm=application(group,1,backing);if(warm.errors)return 88;
 char path[128];snprintf(path,sizeof(path),"/output/applications-%u.csv",group);FILE *out=fopen(path,"w");if(!out)return 89;
 fprintf(out,"block,cell,sequence,group,pid,pgrp,version,units,queries,begin_ns,end_ns,checksum,minor_faults,cpu,errors,tid\n");
 if(token(channel->report[1],'R'))return 90;
 for(;;){char command;if(receive(channel->command[0],&command))return 90;if(command=='F')break;if(command!='C')return 90;
  unsigned cell=state->cell,block=state->block,version=cell==0?0:cell==1?1:cell==2?2:cell==3?(group?1:2):(group?2:1);
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1+((group+block)%2),&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 91;
  if(choose(&views,version,compiled))return 92;
  if(worker_boundary&&(boundary()||boundary()))return 92;
  if(token(channel->report[1],'S')||expect(channel->start[0],'G'))return 92;
  unsigned units=group?100:8;struct sample result=application(group,units,backing);state->result[group]=result;
  fprintf(out,"%u,%s,%u,%u,%d,%d,%u,%u,%u,%llu,%llu,%llu,%ld,%d,%u,%ld\n",block,cells[cell],state->sequence,group,getpid(),getpgrp(),compiled?version:0,units,result.queries,(unsigned long long)result.begin,(unsigned long long)result.end,(unsigned long long)result.checksum,result.faults,result.cpu,result.errors,syscall(SYS_gettid));fflush(out);errors+=result.errors;
  if(token(channel->report[1],'D'))return 92;
 }
 if(compiled&&rt_cooperative_close(&views))return 93;fclose(out);close(backing);return errors;
}
struct thread_work {unsigned group;int backing;struct shared *state;struct channel *channels;int compiled;};
static void *thread_worker(void *opaque){struct thread_work *w=opaque;return (void*)(intptr_t)worker(w->group,w->backing,w->state,w->channels,w->compiled);}
static int threaded_worker(unsigned group,int backing,struct shared *state,struct channel *channels,int compiled,unsigned blocks){
 pthread_barrier_t barrier;if(pthread_barrier_init(&barrier,NULL,2))return 94;worker_boundary=&barrier;
 struct thread_work work={group,backing,state,channels,compiled};pthread_t thread;
 if(pthread_create(&thread,NULL,thread_worker,&work))return 94;
 char path[128];snprintf(path,sizeof(path),"/output/leaders-%u.csv",group);FILE *out=fopen(path,"w");if(!out)return 94;
 fprintf(out,"group,sequence,pid,tid,calls,errors\n");int errors=0;
 /* The leader never selects a view. Exercise the same real entry while its
  * thread's selection is active and both tasks share one mm and fd table. */
 for(unsigned sequence=1;sequence<=blocks*5;++sequence){
  if(boundary())return 94;int bad=0;
  for(unsigned i=0;i<8;++i){void *p=(void*)syscall(SYS_mmap,0UL,4096UL,(unsigned long)PROT_NONE,(unsigned long)(MAP_PRIVATE|MAP_ANONYMOUS),~0UL,0UL);if(p==MAP_FAILED)bad++;else bad+=munmap(p,4096)!=0;}
  fprintf(out,"%u,%u,%d,%ld,8,%d\n",group,sequence,getpid(),syscall(SYS_gettid),bad);fflush(out);errors+=bad;
  if(boundary())return 94;
 }
 void *result=NULL;if(pthread_join(thread,&result))return 94;errors+=(int)(intptr_t)result;
 fclose(out);pthread_barrier_destroy(&barrier);worker_boundary=NULL;return errors;
}
int main(int argc,char **argv){
 if(argc<2||argc>3||(argc==3&&strcmp(argv[2],"--worker-threads")))return 2;unsigned blocks=strtoul(argv[1],NULL,10);if(!blocks||blocks>32)return 2;
 int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;struct rt_cooperative_views root={};
 if(compiled&&rt_cooperative_open(&root,"/task-manager.o"))return 3;
 if(file_hash("/output/database-before.sha256"))return 3;
 int backing=open("/shared.db",O_RDONLY);if(backing<0)return 4;struct shared *state=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(state==MAP_FAILED)return 4;
 struct channel channels[2];for(unsigned g=0;g<2;++g)if(pipe2(channels[g].command,O_CLOEXEC)||pipe2(channels[g].start,O_CLOEXEC)||pipe2(channels[g].report,O_CLOEXEC))return 4;
 pid_t pids[2];for(unsigned g=0;g<2;++g){pids[g]=fork();if(pids[g]<0)return 5;if(!pids[g])_exit(argc==3?threaded_worker(g,backing,state,channels,compiled,blocks):worker(g,backing,state,channels,compiled));}
 for(unsigned g=0;g<2;++g){close(channels[g].command[0]);close(channels[g].start[0]);close(channels[g].report[1]);if(expect(channels[g].report[0],'R'))return 6;}
 FILE *pairs=fopen("/output/pairs.csv","w");if(!pairs)return 7;fprintf(pairs,"block,cell,sequence,begin_ns,end_ns,makespan_ns,overlap_ns,errors\n");unsigned sequence=0,errors=0;uint64_t checksums[2]={};
 for(unsigned block=0;block<blocks;++block)for(unsigned order=0;order<5;++order){state->block=block;state->cell=(order+block)%5;state->sequence=++sequence;
  for(unsigned g=0;g<2;++g)if(token(channels[g].command[1],'C'))return 8;
  for(unsigned g=0;g<2;++g)if(expect(channels[g].report[0],'S'))return 8;
  uint64_t begin=now();for(unsigned g=0;g<2;++g)if(token(channels[g].start[1],'G'))return 8;
  for(unsigned g=0;g<2;++g)if(expect(channels[g].report[0],'D'))return 8;
  uint64_t end=now();struct sample a=state->result[0],b=state->result[1];long long overlap=(long long)(a.end<b.end?a.end:b.end)-(long long)(a.begin>b.begin?a.begin:b.begin);
  fprintf(pairs,"%u,%s,%u,%llu,%llu,%llu,%lld,%u\n",block,cells[state->cell],sequence,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),overlap,a.errors+b.errors);fflush(pairs);errors+=a.errors+b.errors;checksums[0]+=a.checksum;checksums[1]+=b.checksum;
 }
 for(unsigned g=0;g<2;++g)if(token(channels[g].command[1],'F'))return 9;
 for(unsigned g=0;g<2;++g){int status=0;if(waitpid(pids[g],&status,0)!=pids[g]||status){fprintf(stderr,"worker %u status %d\n",g,status);errors++;}}
 if(compiled&&rt_cooperative_close(&root))return 10;
 if(file_hash("/output/database-after.sha256"))return 10;
 printf("blocks,%u,scans,%u,lookups,%u,scan_sum,%llu,lookup_sum,%llu,errors,%u\n",blocks,blocks*5*8,blocks*5*100,(unsigned long long)checksums[0],(unsigned long long)checksums[1],errors);
 FILE *version=fopen("/output/sqlite-version.txt","w");if(!version)return 11;fprintf(version,"%s\n%s\n",sqlite3_libversion(),sqlite3_sourceid());fclose(version);
 fclose(pairs);munmap(state,4096);close(backing);return errors?12:0;
}
