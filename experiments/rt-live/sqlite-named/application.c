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
#include "../../../runtime/link/include/cooperative_views.h"
#include "cli_process.h"
#include "open_retry.h"
#include "memory_unmap.h"
#include "transfer_alias.h"
#include "owner_alias.h"
#include "../../../runtime/link/include/policy_selection.h"

#define ROWS 16384U
static const char *cells[]={"native","unchanged","eager","per-process","reverse"};
struct sample {uint64_t begin,end,checksum;long faults;unsigned queries,errors;int cpu;pid_t child;};
struct shared {struct sample result[2];unsigned sequence,cell,block,selected[2];};
struct channel {int command[2],start[2],report[2],delegation[2],acknowledgement[2];};
static pthread_barrier_t *worker_boundary;
static int recover_views;
static int sqlite_cli;
static int retire_views;
static int open_retry;
static int live_offers;
static int late_offer;
static int transfer_alias;
static int owner_alias;
static int learn_policies;
#define PILOT_BLOCKS 8U
static int live_producer=-1;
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
/* Run the packaged CLI unchanged. One subprocess consumes the whole batch;
 * each .open deliberately creates the same fresh connection as the library
 * workload. The child inherits only the calling worker's selected task view.
 * Scripts are prepared outside the priced window, stdout is checked inside. */
static int cli_script(unsigned group,unsigned units,char *path,size_t length){
 snprintf(path,length,"/tmp/sqlite-%u-%u.sql",group,units);
 FILE *script=fopen(path,"w");if(!script)return 1;
 fputs(".bail on\n",script);
 for(unsigned i=0;i<units;++i){
  fputs(".open --readonly 'file:/shared.db?immutable=1&vfs=unix-none'\nPRAGMA cache_size=-64;\nPRAGMA mmap_size=1073741824;\n",script);
  if(group)fprintf(script,"SELECT v FROM data WHERE id=%u;\n",(i*7919U+37U)%ROWS);
  else fputs("SELECT sum(v),count(*) FROM data;\n",script);
 }
 return fclose(script)!=0;
}
static int cli_batch(unsigned group,unsigned units,struct sample *result){
 char path[128];snprintf(path,sizeof(path),"/tmp/sqlite-%u-%u.sql",group,units);
 int input=open(path,O_RDONLY|O_CLOEXEC),output[2];if(input<0||pipe2(output,O_CLOEXEC))return 1;
 pid_t child=cli_start(input,output);if(child<0){close(input);close(output[0]);close(output[1]);return 1;}
 result->child=child;
 close(input);close(output[1]);FILE *stream=fdopen(output[0],"r");int errors=!stream;
 if(stream){
  char *line=NULL;size_t capacity=0;
  for(unsigned i=0;i<units;++i){
   if(getline(&line,&capacity,stream)<0||strcmp(line,"1073741824\n")){fprintf(stderr,"cli-mmap-output group=%u units=%u query=%u errno=%d line=%s\n",group,units,i,errno,line?line:"<null>");errors++;break;}
   char expected[128];uint64_t wanted=group?(uint64_t)((i*7919U+37U)%ROWS)*17+3:(uint64_t)ROWS*(ROWS-1)/2*17+(uint64_t)ROWS*3;
   if(group)snprintf(expected,sizeof(expected),"%llu\n",(unsigned long long)wanted);
   else snprintf(expected,sizeof(expected),"%llu|%u\n",(unsigned long long)wanted,ROWS);
   if(getline(&line,&capacity,stream)<0||strcmp(line,expected)){fprintf(stderr,"cli-query-output group=%u units=%u query=%u errno=%d line=%s expected=%s\n",group,units,i,errno,line?line:"<null>",expected);errors++;break;}
   result->checksum+=wanted;result->queries++;
  }
  /* Drain even on mismatch so a diagnostic child cannot block in write. */
  int extra=0;while(getline(&line,&capacity,stream)>=0)extra=1;
  errors+=extra||ferror(stream);free(line);errors+=fclose(stream)!=0;
 }else close(output[0]);
 int status=0;pid_t reaped=waitpid(child,&status,0);if(errors||reaped!=child||status)fprintf(stderr,"cli-completion group=%u units=%u child=%d reaped=%d status=%d errors=%d queries=%u errno=%d\n",group,units,child,reaped,status,errors,result->queries,errno);errors+=reaped!=child||status!=0;return errors;
}
static int cli_submit(struct held_cli *client){
 if(fputs(".bail on\n.open --readonly 'file:/shared.db?immutable=1&vfs=unix-none'\nPRAGMA cache_size=-64;\nPRAGMA mmap_size=1073741824;\nSELECT v FROM data WHERE id=37;\n",client->input)<0)return 1;
 return fflush(client->input)!=0;
}
static int cli_reply(struct held_cli *client){
 char *line=NULL;size_t capacity=0;int bad=getline(&line,&capacity,client->output)<0||strcmp(line,"1073741824\n");
 if(!bad)bad=getline(&line,&capacity,client->output)<0||strcmp(line,"632\n");free(line);return bad;
}
/* Cold capability retirement while ordinary fork/exec children retain their
 * independently inherited task selections. No child uses the copied owner. */
static int retirement_controls(unsigned group,int backing,struct rt_cooperative_views *views,int compiled){
 char path[128];snprintf(path,sizeof(path),"/output/retirement-%u.csv",group);FILE *out=fopen(path,"w");if(!out)return 97;
 fprintf(out,"group,check,rc,expected,child_pid,version,errors\n");int errors=0;
#define RETIRE_CHECK(label,expr,wanted,valid,pid,version) do{int rt_rc=(expr),rt_wanted=(wanted),rt_bad=rt_rc!=rt_wanted||!(valid);fprintf(out,"%u,%s,%d,%d,%d,%d,%d\n",group,label,rt_rc,rt_wanted,(int)(pid),compiled?(version):0,rt_bad);fflush(out);errors+=rt_bad;}while(0)
 if(choose(views,1,compiled))return 97;
 unsigned char expected[4096];if(pread(backing,expected,sizeof(expected),4096)!=sizeof(expected))return 97;
 void *alias=mmap(NULL,sizeof(expected),PROT_READ,MAP_SHARED,backing,4096);sqlite3 *db=open_database(backing);uint64_t sum=0;
 if(alias==MAP_FAILED||!db)return 97;
 struct held_cli old={},incoming={};if(cli_hold(&old))return 97;
 RETIRE_CHECK("old-child-before-retire",cli_submit(&old)||cli_reply(&old),0,1,old.pid,1);
 int offered=compiled?views->descriptors[1]:-1,previous=compiled?views->owner.current:-1;
 RETIRE_CHECK("retire-selected-offer",compiled?rt_cooperative_retire(views,1):0,0,!compiled||(views->descriptors[1]==-2&&fcntl(offered,F_GETFD)==-1&&fcntl(previous,F_GETFD)>=0),old.pid,1);
 RETIRE_CHECK("retired-index-refuses",compiled?rt_cooperative_begin(views,1):0,compiled?-EBADF:0,!compiled||(!views->owner.active&&views->owner.current==previous),old.pid,1);
 RETIRE_CHECK("incoming-trial",compiled?rt_cooperative_begin(views,2):0,0,!compiled||(views->owner.active&&views->owner.published&&views->owner.previous==previous),0,2);
 int current=compiled?views->owner.current:-1;offered=compiled?views->descriptors[2]:-1;
 RETIRE_CHECK("retire-trial-offer",compiled?rt_cooperative_retire(views,2):0,0,!compiled||(views->descriptors[2]==-2&&fcntl(offered,F_GETFD)==-1&&fcntl(previous,F_GETFD)>=0&&fcntl(current,F_GETFD)>=0),0,2);
 if(cli_hold(&incoming))return 97;
 int submitted=cli_submit(&old)||cli_submit(&incoming);
 RETIRE_CHECK("old-child-during-new-trial",submitted||cli_reply(&old),0,1,old.pid,1);
 RETIRE_CHECK("new-child-during-trial",cli_reply(&incoming),0,1,incoming.pid,2);
 RETIRE_CHECK("rollback-after-offer-retirement",compiled?rt_cooperative_finish(views,0):0,0,!compiled||(!views->owner.active&&views->owner.current==previous&&fcntl(previous,F_GETFD)>=0&&fcntl(current,F_GETFD)==-1),0,1);
 RETIRE_CHECK("retired-incoming-refuses",compiled?rt_cooperative_begin(views,2):0,compiled?-EBADF:0,!compiled||!views->owner.active,0,1);
 RETIRE_CHECK("owner-native",compiled?choose(views,0,1):0,0,!compiled||(views->owner.current==-1&&fcntl(previous,F_GETFD)==-1),0,0);
 RETIRE_CHECK("owner-close-with-live-children",compiled?rt_cooperative_close(views):0,0,!compiled||(!views->owner.initialized&&!views->manager&&!views->descriptors),0,0);
 RETIRE_CHECK("old-child-after-owner-close",cli_submit(&old)||cli_reply(&old),0,1,old.pid,1);
 RETIRE_CHECK("new-child-after-owner-close",cli_submit(&incoming)||cli_reply(&incoming),0,1,incoming.pid,2);
 RETIRE_CHECK("original-live-objects",query(db,group,37,&sum),0,!memcmp(alias,expected,sizeof(expected)),0,0);
 RETIRE_CHECK("old-child-drained",cli_end(&old),0,1,old.pid,1);
 RETIRE_CHECK("new-child-drained",cli_end(&incoming),0,1,incoming.pid,2);
 errors+=sqlite3_close(db)!=SQLITE_OK;errors+=munmap(alias,sizeof(expected))!=0;fclose(out);return errors;
#undef RETIRE_CHECK
}
static struct sample application(unsigned group,unsigned units,int fd){
 struct sample result={};struct rusage before,after;if(getrusage(RUSAGE_SELF,&before))_exit(81);
 result.cpu=sched_getcpu();result.begin=now();
 if(sqlite_cli)result.errors+=cli_batch(group,units,&result);
 else for(unsigned i=0;i<units;++i){sqlite3 *db=open_database(fd);if(!db){result.errors++;break;}
  result.errors+=query(db,group,(i*7919U+37U)%ROWS,&result.checksum);result.errors+=sqlite3_close(db)!=SQLITE_OK;result.queries++;}
 result.end=now();result.errors+=sched_getcpu()!=result.cpu;if(getrusage(RUSAGE_SELF,&after))_exit(81);result.faults=after.ru_minflt-before.ru_minflt;return result;
}
static int controls(unsigned group,int backing,struct rt_cooperative_views *views,int compiled){
 char path[128];snprintf(path,sizeof(path),"/output/checks-%u.csv",group);FILE *out=fopen(path,"w");if(!out)return 82;
 fprintf(out,"group,version,check,errors\n");int errors=0;unsigned char expected[8192];
 char unmap_path[128];snprintf(unmap_path,sizeof(unmap_path),"/output/unmap-%u.csv",group);FILE *unmaps=fopen(unmap_path,"w");if(!unmaps)return 82;fputs("group,version,check,errors\n",unmaps);
 if(pread(backing,expected,sizeof(expected),4096)!=sizeof(expected))return 83;
 struct stat inherited,named;if(fstat(backing,&inherited)||stat("/shared.db",&named))return 83;
 char object_path[128];snprintf(object_path,sizeof(object_path),"/output/object-%u.csv",group);FILE *object=fopen(object_path,"w");if(!object)return 83;fprintf(object,"group,device,inode,bytes,access\n%u,%llu,%llu,%llu,%d\n",group,(unsigned long long)inherited.st_dev,(unsigned long long)inherited.st_ino,(unsigned long long)inherited.st_size,fcntl(backing,F_GETFL)&O_ACCMODE);fclose(object);
 fprintf(out,"%u,0,same-inode,%d\n",group,inherited.st_ino!=named.st_ino||inherited.st_dev!=named.st_dev);
 errors+=inherited.st_ino!=named.st_ino||inherited.st_dev!=named.st_dev;
 for(unsigned v=0;v<3;++v){
  if(choose(views,v,compiled))return 84;
  void *alias=(void*)syscall(SYS_mmap,0UL,(unsigned long)sizeof(expected),(unsigned long)PROT_READ,(unsigned long)MAP_SHARED,(unsigned long)backing,4096UL);int bad=alias==MAP_FAILED||memcmp(alias,expected,sizeof(expected));
  fprintf(out,"%u,%u,nonzero-file-offset,%d\n",group,v,bad);errors+=bad;
  if(alias!=MAP_FAILED)errors+=memory_unmap_checks(unmaps,group,v,backing,alias);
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
 if(choose(views,0,compiled))return 84;fclose(unmaps);fclose(out);return errors;
}
static int recovery_controls(unsigned group,int backing,struct rt_cooperative_views *views,int compiled){
 char path[128];snprintf(path,sizeof(path),"/output/recovery-%u.csv",group);FILE *out=fopen(path,"w");if(!out)return 95;
 fprintf(out,"group,check,rc,expected,active,published,errors\n");int errors=0;
#define RECOVERY_CHECK(label,rc,wanted,valid) do{int rt_check_rc=(rc),rt_check_expected=(wanted),rt_check_bad=rt_check_rc!=rt_check_expected||!(valid);fprintf(out,"%u,%s,%d,%d,%d,%d,%d\n",group,label,rt_check_rc,rt_check_expected,compiled?views->owner.active:0,compiled?views->owner.published:0,rt_check_bad);fflush(out);errors+=rt_check_bad;}while(0)
 RECOVERY_CHECK("healthy-owner-refuses-recovery",compiled?rt_cooperative_recover(views,"/task-manager.o"):0,compiled?-EINVAL:0,1);
 if(choose(views,1,compiled))return 95;
 unsigned char expected[4096];if(pread(backing,expected,sizeof(expected),4096)!=sizeof(expected))return 95;
 void *alias=mmap(NULL,sizeof(expected),PROT_READ,MAP_SHARED,backing,4096);
 sqlite3 *db=open_database(backing);uint64_t sum=0;
 RECOVERY_CHECK("live-objects-before-trial",0,0,alias!=MAP_FAILED&&!memcmp(alias,expected,sizeof(expected))&&db&&!query(db,group,37,&sum));
 if(compiled&&rt_cooperative_begin(views,2))return 95;
 if(compiled){
  struct bpf_object *original=views->manager;int current=views->owner.current,previous=views->owner.previous;
  if(bpf_map_freeze(bpf_object__find_map_fd_by_name(views->manager,"task_requests")))return 95;
  RECOVERY_CHECK("frozen-rollback",rt_cooperative_finish(views,0),-EPERM,views->owner.active&&!views->owner.published);
  RECOVERY_CHECK("pending-commit-refuses",rt_cooperative_finish(views,1),-EOWNERDEAD,views->owner.active);
  RECOVERY_CHECK("pending-begin-refuses",rt_cooperative_begin(views,0),-EBUSY,views->owner.active);
  RECOVERY_CHECK("pending-close-retains-leases",rt_cooperative_close(views),-EBUSY,views->owner.current==current&&views->owner.previous==previous);
  RECOVERY_CHECK("missing-manager-retains-leases",rt_cooperative_recover(views,"/missing-task-manager.o"),-ENOENT,views->manager==original&&views->owner.current==current&&views->owner.previous==previous&&fcntl(current,F_GETFD)>=0&&fcntl(previous,F_GETFD)>=0);
  RECOVERY_CHECK("wrong-manager-retains-leases",rt_cooperative_recover(views,"/manager.o"),-EPROTOTYPE,views->manager==original&&views->owner.current==current&&views->owner.previous==previous&&fcntl(current,F_GETFD)>=0&&fcntl(previous,F_GETFD)>=0);
  RECOVERY_CHECK("fresh-manager-restores-prior-view",rt_cooperative_recover(views,"/task-manager.o"),0,views->manager!=original&&!views->owner.active&&!views->owner.published&&views->owner.current==previous&&views->owner.previous==-1&&fcntl(previous,F_GETFD)>=0&&fcntl(current,F_GETFD)==-1);
  if(bpf_map_freeze(bpf_object__find_map_fd_by_name(views->manager,"task_requests")))return 95;
  RECOVERY_CHECK("frozen-close-retains-prior-view",rt_cooperative_close(views),-EPERM,views->owner.active&&!views->owner.published&&views->owner.current==-1&&views->owner.previous==previous&&fcntl(previous,F_GETFD)>=0);
  RECOVERY_CHECK("recover-failed-close",rt_cooperative_recover(views,"/task-manager.o"),0,!views->owner.active&&views->owner.current==previous&&views->owner.previous==-1&&fcntl(previous,F_GETFD)>=0);
 }else{
  const char *labels[]={"frozen-rollback","pending-commit-refuses","pending-begin-refuses","pending-close-retains-leases","missing-manager-retains-leases","wrong-manager-retains-leases","fresh-manager-restores-prior-view","frozen-close-retains-prior-view","recover-failed-close"};
  for(unsigned i=0;i<sizeof(labels)/sizeof(labels[0]);++i)RECOVERY_CHECK(labels[i],0,0,1);
 }
 RECOVERY_CHECK("live-objects-after-recovery",0,0,alias!=MAP_FAILED&&!memcmp(alias,expected,sizeof(expected))&&db&&!query(db,group,37,&sum));
 if(db&&sqlite3_close(db)!=SQLITE_OK)errors++;
 if(alias!=MAP_FAILED&&munmap(alias,sizeof(expected)))errors++;
 if(choose(views,0,compiled))return 95;fclose(out);return errors;
#undef RECOVERY_CHECK
}
static int worker(unsigned group,int backing,struct shared *state,struct channel *channels,int compiled){
 if(setpgid(0,0))return 85;
 for(unsigned g=0;g<2;++g){close(channels[g].command[1]);close(channels[g].start[1]);close(channels[g].report[0]);if(g!=group){close(channels[g].command[0]);close(channels[g].start[0]);close(channels[g].report[1]);}}
 struct channel *channel=&channels[group];struct rt_cooperative_views views={};
 if(live_offers)for(unsigned g=0;g<2;++g){close(channels[g].delegation[1]);close(channels[g].acknowledgement[0]);if(g!=group){close(channels[g].delegation[0]);close(channels[g].acknowledgement[1]);}}
 if(open_retry){char path[96];snprintf(path,sizeof(path),"/output/open-%u.csv",group);FILE *audit=fopen(path,"w");if(!audit)return 98;int failures=open_retry_controls(audit,group,"/manager.o");fclose(audit);if(failures)return 98;}
 if(compiled&&rt_cooperative_open(&views,"/task-manager.o"))return 86;
 int errors=controls(group,backing,&views,compiled);if(errors)return 87;
 if(recover_views&&(errors=recovery_controls(group,backing,&views,compiled)))return 95;
 if(sqlite_cli){char path[128];if(cli_script(group,1,path,sizeof(path))||cli_script(group,group?100:8,path,sizeof(path)))return 96;}
 cpu_set_t initial_cpus;CPU_ZERO(&initial_cpus);CPU_SET(1+group,&initial_cpus);if(sched_setaffinity(0,sizeof(initial_cpus),&initial_cpus))return 91;
 struct sample warm=application(group,1,backing);if(warm.errors){fprintf(stderr,"warmup group=%u errors=%u queries=%u cpu=%d current_cpu=%d child=%d\n",group,warm.errors,warm.queries,warm.cpu,sched_getcpu(),warm.child);return 88;}
 char path[128];snprintf(path,sizeof(path),"/output/applications-%u.csv",group);FILE *out=fopen(path,"w");if(!out)return 89;
 fprintf(out,"block,cell,sequence,group,pid,pgrp,version,units,queries,begin_ns,end_ns,checksum,minor_faults,cpu,errors,tid,view_slot,child_pid\n");
 unsigned slots[]={0,1,2},imports=0;FILE *offers=NULL,*owner_audit=NULL;void *offer_alias=MAP_FAILED;unsigned char expected_offer[4096];
 if(live_offers){snprintf(path,sizeof(path),"/output/offers-%u.csv",group);offers=fopen(path,"w");if(!offers)return 99;fputs("group,pid,policy,index,errors\n",offers);offer_alias=mmap(NULL,4096,PROT_READ,MAP_SHARED,backing,4096);if(offer_alias==MAP_FAILED||pread(backing,expected_offer,4096,4096)!=4096||memcmp(offer_alias,expected_offer,4096))return 99;}
 if(owner_alias&&compiled){snprintf(path,sizeof(path),"/output/owner-alias-%u.csv",group);owner_audit=fopen(path,"w");if(!owner_audit)return 99;fputs("group,policy,check,rc,expected,previous_live,current_live,errors\n",owner_audit);}
 if(token(channel->report[1],'R'))return 90;
 for(;;){char command;if(receive(channel->command[0],&command))return 90;if(command=='F')break;
  if(command=='I'&&live_offers){
   unsigned index=3+imports;if(imports>=2)return 99;
   if(compiled&&(rt_cooperative_import(&views,channel->delegation[0],channel->acknowledgement[1],live_producer,&index)||index!=3+imports))return 99;
   if(compiled&&owner_alias&&choose(&views,1,compiled))return 99;
   if(compiled&&rt_cooperative_begin(&views,index))return 99;
   if(memcmp(offer_alias,expected_offer,4096))return 99;
   if(compiled&&(owner_alias?owner_alias_checks(owner_audit,group,imports+1,&views):rt_cooperative_finish(&views,0)))return 99;
   if(memcmp(offer_alias,expected_offer,4096))return 99;
   slots[++imports]=index;fprintf(offers,"%u,%d,%u,%u,0\n",group,getpid(),imports,index);fflush(offers);
   if(token(channel->report[1],'I'))return 99;continue;
  }
  if(command!='C'||(live_offers&&imports!=2))return 90;
  unsigned cell=state->cell,block=state->block,version=cell==0?0:cell==1?1:cell==2?2:cell==3?(group?1:2):(group?2:1);
  if(learn_policies&&block>=PILOT_BLOCKS&&cell>=3)version=cell==3?state->selected[group]:3-state->selected[group];
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1+((group+block)%2),&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 91;
  if(choose(&views,slots[version],compiled))return 92;
  if(worker_boundary&&(boundary()||boundary()))return 92;
  if(token(channel->report[1],'S')||expect(channel->start[0],'G'))return 92;
  unsigned units=group?100:8;struct sample result=application(group,units,backing);state->result[group]=result;
  fprintf(out,"%u,%s,%u,%u,%d,%d,%u,%u,%u,%llu,%llu,%llu,%ld,%d,%u,%ld,%u,%d\n",block,cells[cell],state->sequence,group,getpid(),getpgrp(),compiled?version:0,units,result.queries,(unsigned long long)result.begin,(unsigned long long)result.end,(unsigned long long)result.checksum,result.faults,result.cpu,result.errors,syscall(SYS_gettid),slots[version],result.child);fflush(out);errors+=result.errors;
  if(token(channel->report[1],'D'))return 92;
 }
 if(retire_views&&(errors+=retirement_controls(group,backing,&views,compiled)))return 97;
 if(compiled&&rt_cooperative_close(&views))return 93;if(offers)fclose(offers);if(owner_audit)fclose(owner_audit);if(live_offers){close(channel->delegation[0]);close(channel->acknowledgement[1]);close(live_producer);if(munmap(offer_alias,4096))return 99;}fclose(out);close(backing);return errors;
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
/* Test coordination only: wait for the producer's ordinary flushed command
 * replies before consuming its queued offer. No timeout shortening or injected
 * return value;the real named offer must time out first. */
static int late_receive(struct rt_cooperative_views *root,int backing,int compiled,unsigned *index){
 FILE *out=fopen("/output/late-offer.csv","w");if(!out)return 99;
 fputs("check,exercised,rc,expected,errors\n",out);int errors=0;
#define LATE_CHECK(label,value,wanted) do{int rt_actual=(value),rt_expected=(wanted),rt_bad=rt_actual!=rt_expected;fprintf(out,"%s,%d,%d,%d,%d\n",label,compiled,rt_actual,rt_expected,rt_bad);fflush(out);errors+=rt_bad;}while(0)
 if(compiled){
  unsigned replies=0;for(unsigned attempt=0;attempt<30000;++attempt){
   FILE *journal=fopen("/output/session-0/commands.jsonl","r");replies=0;
   if(journal){int c;while((c=fgetc(journal))!=EOF)replies+=c=='\n';fclose(journal);}
   if(replies>=13)break;usleep(1000);
  }
  LATE_CHECK("producer-finished-retirement-and-fd-reuse",replies>=13?0:-ETIMEDOUT,0);
  int received=rt_cooperative_receive(root,index);
  LATE_CHECK("late-receipt-loses-ack-only",received,-EPIPE);
  LATE_CHECK("received-capability-appended",root->count==4&&*index==3?0:-EBADF,0);
  if(errors){fclose(out);return 99;}
  int rc=rt_cooperative_begin(root,*index);LATE_CHECK("late-view-selects",rc,0);if(rc){fclose(out);return 99;}
 }
 unsigned char expected=0;if(pread(backing,&expected,1,4096)!=1){fclose(out);return 99;}
 void *alias=mmap(NULL,4096,PROT_READ,MAP_SHARED,backing,4096);
 LATE_CHECK("original-policy-maps",alias==MAP_FAILED?-errno:0,0);
 if(alias==MAP_FAILED){fclose(out);return 99;}
 struct rusage before={},after={};getrusage(RUSAGE_SELF,&before);getrusage(RUSAGE_SELF,&after);
 getrusage(RUSAGE_SELF,&before);unsigned char actual=*(volatile unsigned char*)alias;getrusage(RUSAGE_SELF,&after);
 LATE_CHECK("correct-original-policy-fault",after.ru_minflt-before.ru_minflt,1);
 LATE_CHECK("shared-file-byte",actual==expected?0:-EIO,0);
 LATE_CHECK("late-mapping-released",munmap(alias,4096)?-errno:0,0);
 LATE_CHECK("late-trial-restores-native",compiled?rt_cooperative_finish(root,0):0,0);
 fclose(out);return errors?99:0;
#undef LATE_CHECK
}
int main(int argc,char **argv){
 if(argc<2||argc>10)return 2;int worker_threads=0;
 for(int i=2;i<argc;++i){if(!strcmp(argv[i],"--worker-threads"))worker_threads=1;else if(!strcmp(argv[i],"--recover-views"))recover_views=1;else if(!strcmp(argv[i],"--sqlite-cli"))sqlite_cli=1;else if(!strcmp(argv[i],"--retire-views"))retire_views=1;else if(!strcmp(argv[i],"--open-retry"))open_retry=1;else if(!strcmp(argv[i],"--live-offers"))live_offers=1;else if(!strcmp(argv[i],"--late-offer"))late_offer=live_offers=1;else if(!strcmp(argv[i],"--owner-alias"))owner_alias=live_offers=1;else if(!strcmp(argv[i],"--learn-policies"))learn_policies=1;else if(!strcmp(argv[i],"--transfer-alias"))transfer_alias=live_offers=1;else return 2;}
 if(sqlite_cli&&worker_threads)return 2; /* fork/exec from a single-threaded owner */
 if(retire_views&&!sqlite_cli)return 2;
 if(live_offers&&(!sqlite_cli||worker_threads))return 2;
 unsigned blocks=strtoul(argv[1],NULL,10);if(!blocks||blocks>32||(learn_policies&&blocks<=PILOT_BLOCKS))return 2;
 int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;struct rt_cooperative_views root={};
 if(compiled&&rt_cooperative_open(&root,"/task-manager.o"))return 3;
 if(file_hash("/output/database-before.sha256"))return 3;
 int backing=open("/shared.db",O_RDONLY);if(backing<0)return 4;struct shared *state=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(state==MAP_FAILED)return 4;
 struct channel channels[2];for(unsigned g=0;g<2;++g)if(pipe2(channels[g].command,O_CLOEXEC)||pipe2(channels[g].start,O_CLOEXEC)||pipe2(channels[g].report,O_CLOEXEC)||(live_offers&&(pipe2(channels[g].delegation,O_CLOEXEC)||pipe2(channels[g].acknowledgement,O_CLOEXEC))))return 4;
 if(live_offers&&(live_producer=syscall(SYS_pidfd_open,getpid(),0))<0)return 4;
 pid_t pids[2];for(unsigned g=0;g<2;++g){pids[g]=fork();if(pids[g]<0)return 5;if(!pids[g])_exit(worker_threads?threaded_worker(g,backing,state,channels,compiled,blocks):worker(g,backing,state,channels,compiled));}
 for(unsigned g=0;g<2;++g){close(channels[g].command[0]);close(channels[g].start[0]);close(channels[g].report[1]);if(expect(channels[g].report[0],'R'))return 6;}
 if(live_offers){
  FILE *aliases=NULL;
  if(transfer_alias){aliases=fopen("/output/transfer-alias.csv","w");if(!aliases)return 99;fputs("offer,group,check,rc,expected,pin_live,reused_pin,resource_live,errors\n",aliases);fflush(aliases);}
  for(unsigned g=0;g<2;++g){close(channels[g].delegation[0]);close(channels[g].acknowledgement[1]);}
  if(compiled){
   const char *text=getenv("RT_WORKLOAD_READY_FD");char *end=NULL;errno=0;long fd=text?strtol(text,&end,10):-1;int64_t pid=getpid();
   if(!text||errno||end==text||*end||fd<0||fd>INT_MAX||rt_view_write(fd,&pid,sizeof(pid))||close(fd))return 99;
  }
  unsigned delayed=3;if(late_offer&&late_receive(&root,backing,compiled,&delayed))return 99;
  for(unsigned offer=0;offer<2;++offer){
   unsigned index=late_offer?(offer?2:delayed):0;if(!late_offer&&compiled&&(rt_cooperative_receive(&root,&index)||index!=3+offer))return 99;
   for(unsigned g=0;g<2;++g){
    struct rt_cooperative_transfer transfer={},copy={};
    if(compiled&&rt_cooperative_delegate_begin(&root,index,channels[g].delegation[1],&transfer))return 99;
    if(compiled&&transfer_alias&&transfer_alias_begin_check(aliases,offer,g,&transfer,&copy))return 99;
    if(token(channels[g].command[1],'I'))return 99;
    if(expect(channels[g].report[0],'I'))return 99;
    if(compiled&&(transfer_alias?transfer_alias_finish_check(aliases,offer,g,&transfer,&copy,channels[g].acknowledgement[0],3+offer):rt_cooperative_delegate_finish(&transfer,channels[g].acknowledgement[0],3+offer)))return 99;
   }
  }
  // The producer retires its candidates before releasing application batches.
  if(compiled){unsigned index=0;if((!late_offer&&(rt_cooperative_receive(&root,&index)||index!=5||root.descriptors[index]!=-1))||rt_cooperative_close(&root))return 99;}
  for(unsigned g=0;g<2;++g){close(channels[g].delegation[1]);close(channels[g].acknowledgement[0]);}close(live_producer);
  if(aliases)fclose(aliases);
 }
 FILE *pairs=fopen("/output/pairs.csv","w");if(!pairs)return 7;fprintf(pairs,"block,cell,sequence,begin_ns,end_ns,makespan_ns,overlap_ns,errors\n");unsigned sequence=0,errors=0;uint64_t checksums[2]={};
 struct rt_policy_sample pilot[PILOT_BLOCKS*8];size_t pilot_count=0;
 FILE *decisions=NULL,*training=NULL;
 if(learn_policies){decisions=fopen("/output/policy-choices.csv","w");training=fopen("/output/policy-training.csv","w");if(!decisions||!training)return 7;fputs("group,policy,samples,median_ns,pilot_blocks,validation_blocks\n",decisions);fputs("block,cell,group,policy,cost_ns\n",training);}
 for(unsigned block=0;block<blocks;++block)for(unsigned order=0;order<5;++order){state->block=block;state->cell=(order+block)%5;state->sequence=++sequence;
  for(unsigned g=0;g<2;++g)if(token(channels[g].command[1],'C'))return 8;
  for(unsigned g=0;g<2;++g)if(expect(channels[g].report[0],'S'))return 8;
  uint64_t begin=now();for(unsigned g=0;g<2;++g)if(token(channels[g].start[1],'G'))return 8;
  for(unsigned g=0;g<2;++g)if(expect(channels[g].report[0],'D'))return 8;
  uint64_t end=now();struct sample a=state->result[0],b=state->result[1];long long overlap=(long long)(a.end<b.end?a.end:b.end)-(long long)(a.begin>b.begin?a.begin:b.begin);
  if(learn_policies&&block<PILOT_BLOCKS&&state->cell){
   for(unsigned g=0;g<2;++g){unsigned c=state->cell,v=c==1?1:c==2?2:c==3?(g?1:2):(g?2:1);struct sample sample=state->result[g];
    if(sample.errors||sample.end<sample.begin||pilot_count>=sizeof(pilot)/sizeof(pilot[0]))return 13;
    pilot[pilot_count++]=(struct rt_policy_sample){g,v,sample.end-sample.begin};fprintf(training,"%u,%s,%u,%u,%llu\n",block,cells[c],g,v,(unsigned long long)(sample.end-sample.begin));
   }
  }
  if(learn_policies&&block==PILOT_BLOCKS-1&&order==4){for(unsigned g=0;g<2;++g){struct rt_policy_choice choice={};if(rt_policy_choose(pilot,pilot_count,g,2,&choice))return 13;state->selected[g]=choice.policy;fprintf(decisions,"%u,%u,%u,%llu,%u,%u\n",g,choice.policy,choice.samples,(unsigned long long)choice.median,PILOT_BLOCKS,blocks-PILOT_BLOCKS);}fflush(decisions);fflush(training);}
  fprintf(pairs,"%u,%s,%u,%llu,%llu,%llu,%lld,%u\n",block,cells[state->cell],sequence,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),overlap,a.errors+b.errors);fflush(pairs);errors+=a.errors+b.errors;checksums[0]+=a.checksum;checksums[1]+=b.checksum;
 }
 for(unsigned g=0;g<2;++g)if(token(channels[g].command[1],'F'))return 9;
 for(unsigned g=0;g<2;++g){int status=0;if(waitpid(pids[g],&status,0)!=pids[g]||status){fprintf(stderr,"worker %u status %d\n",g,status);errors++;}}
 if(compiled&&!live_offers&&rt_cooperative_close(&root))return 10;
 if(file_hash("/output/database-after.sha256"))return 10;
 printf("blocks,%u,scans,%u,lookups,%u,scan_sum,%llu,lookup_sum,%llu,errors,%u\n",blocks,blocks*5*8,blocks*5*100,(unsigned long long)checksums[0],(unsigned long long)checksums[1],errors);
 FILE *version=fopen("/output/sqlite-version.txt","w");if(!version)return 11;fprintf(version,"%s\n%s\n",sqlite3_libversion(),sqlite3_sourceid());fclose(version);
 if(decisions)fclose(decisions);if(training)fclose(training);
 fclose(pairs);munmap(state,4096);close(backing);return errors?12:0;
}
