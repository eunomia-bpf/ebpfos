// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <limits.h>
#include <linux/close_range.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/prctl.h>
#include <sys/utsname.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "../../../runtime/include/cooperative_views.h"
#include "group_faults.h"
#include "credential_alias.h"
#include "credential_bytes.h"
#define PROGRESS "/rt-directory-progress"
struct shared {pthread_barrier_t gate;unsigned personality;pid_t parent,parent_pgrp,initial_sid,leaders[2];dev_t device;ino_t inode;off_t saved,end;unsigned uids[2][3],gids[2][3],before_uids[2][3],before_gids[2][3],pre_checks[2],exec_round[2];pid_t before_pid[2];gid_t groups[2][GROUP_CAPACITY],expected_groups[2][GROUP_CAPACITY];unsigned group_count[2],group_replacements[2];unsigned uid_prefix[2][3],gid_prefix[2][3];unsigned expected_uid[2],expected_gid[2],credential_rounds[2],real_uid_rounds[2],saved_uid_rounds[2];unsigned cpus[2],chosen[2],cpu_out[2],node_out[2],child_checks[2];pid_t child_pgrp[2];uint64_t visits[2][2];unsigned done;_Atomic unsigned ready[2],stop,failure,move_sessions,session_moved[2],exit_leaders,leader_exit_ready[2],stop_thread[2],reaped[2],parent_handoff_closed,exec_survivor,thread_exec_done,fork_survivor,descendant_ready,descendant_adopted,exec_descendant,descendant_exec_done;_Atomic uint64_t iterations[2],thread_iterations[2];uint64_t begin_ns[2],leader_exit_ns[2],thread_pre_exec_rounds[2],thread_exec_ns[2];pid_t initial_thread_tid[2],descendant_pid;uint64_t fork_before_rounds,parent_exit_ns,descendant_pre_exec_rounds,descendant_exec_ns;};
_Static_assert(sizeof(struct shared)<=4096,"shared state exceeds its mapping");
struct entry {uint64_t inode;int64_t offset;unsigned short reclen;unsigned char type;char name[];};
struct scan {unsigned tasks,dots,errors;};
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"shared directory slot %u case %u check %u errno %d\n",slot,index,checks,errno);atomic_store(&s->failure,1);_exit(1);}}while(0)
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(2);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int rendezvous(pthread_barrier_t *gate){int rc=pthread_barrier_wait(gate);return rc==0||rc==PTHREAD_BARRIER_SERIAL_THREAD;}
static struct scan scan(int fd,pid_t parent){
 struct scan result={0};unsigned char bytes[64];
 for(unsigned round=0;round<64;round++){
  long n=syscall(SYS_getdents64,fd,bytes,sizeof(bytes));if(n<0){result.errors++;break;}if(!n)return result;
  for(long pos=0;pos<n;){
   struct entry *e=(void*)(bytes+pos);size_t prefix=offsetof(struct entry,name);
   if((size_t)(n-pos)<prefix+1||e->reclen<prefix+1||e->reclen>(size_t)(n-pos)||!memchr(e->name,0,e->reclen-prefix)){result.errors++;return result;}
   if(!strcmp(e->name,".")||!strcmp(e->name,".."))result.dots++;
   else{char *end;unsigned long id=strtoul(e->name,&end,10);if(*end||id!=(unsigned long)parent||result.tasks||e->type!=4)result.errors++;result.tasks++;}
   pos+=e->reclen;
  }
 }result.errors++;return result;
}
static unsigned queries(struct shared *s,unsigned slot,unsigned index,unsigned effective_uid,unsigned effective_gid){unsigned checks=0;
 s->expected_uid[slot]=effective_uid;s->expected_gid[slot]=effective_gid;s->child_pgrp[slot]=getpgrp();CHECK(umask(002)==002);CHECK(personality(0xffffffffUL)==(int)(s->personality^(slot?0:UNAME26)));
  unsigned uid[3]={10000+100*slot,effective_uid,10001+100*slot};unsigned gid[3]={20000+100*slot,effective_gid,20001+100*slot};gid_t expected_groups[GROUP_CAPACITY];for(unsigned i=0;i<GROUP_CAPACITY;i++){s->groups[slot][i]=UINT_MAX;expected_groups[i]=i<s->group_count[slot]?s->expected_groups[slot][i]:UINT_MAX;}
  CHECK(syscall(SYS_getresuid,s->uids[slot],s->uids[slot]+1,s->uids[slot]+2)==0);CHECK(!memcmp(s->uids[slot],uid,sizeof(uid)));
  CHECK(syscall(SYS_getresgid,s->gids[slot],s->gids[slot]+1,s->gids[slot]+2)==0);CHECK(!memcmp(s->gids[slot],gid,sizeof(gid)));
  CHECK(syscall(SYS_getgroups,GROUP_CAPACITY,s->groups[slot])==s->group_count[slot]);CHECK(!memcmp(s->groups[slot],expected_groups,sizeof(expected_groups)));
  CHECK(syscall(SYS_getgroups,0,NULL)==s->group_count[slot]);gid_t untouched[4]={UINT_MAX,UINT_MAX,UINT_MAX,UINT_MAX},sentinel[4]={UINT_MAX,UINT_MAX,UINT_MAX,UINT_MAX};errno=0;CHECK(syscall(SYS_getgroups,(int)s->group_count[slot]-1,untouched)==-1&&errno==EINVAL);CHECK(!memcmp(untouched,sentinel,sizeof(sentinel)));
  CHECK(syscall(SYS_getcpu,&s->cpu_out[slot],&s->node_out[slot],UINTPTR_MAX)==0);CHECK(s->cpu_out[slot]==s->chosen[slot]&&s->node_out[slot]==0);
  unsigned node=UINT_MAX;errno=0;CHECK(syscall(SYS_getcpu,(void*)UINTPTR_MAX,&node,UINTPTR_MAX)==-1&&errno==EFAULT);CHECK(node==0);
  unsigned second=UINT_MAX,third=UINT_MAX;errno=0;CHECK(syscall(SYS_getresuid,NULL,&second,&third)==-1&&errno==EFAULT);CHECK(second==UINT_MAX&&third==UINT_MAX);
 unsigned group_checks=0;CHECK(group_faults(s->group_count[slot],s->expected_groups[slot],&group_checks)==0);checks+=group_checks;unsigned alias_checks=0;CHECK(credential_alias(SYS_getresuid,uid,&alias_checks)==0);CHECK(credential_alias(SYS_getresgid,gid,&alias_checks)==0);checks+=alias_checks;unsigned byte_checks=0;CHECK(credential_bytes(SYS_getresuid,uid,s->uid_prefix[slot],&byte_checks)==0);CHECK(credential_bytes(SYS_getresgid,gid,s->gid_prefix[slot],&byte_checks)==0);checks+=byte_checks;return checks;
}
static void after_exec(struct shared *s,unsigned slot,unsigned index,int memory,int executable){
 unsigned checks=0;CHECK((fcntl(memory,F_GETFD)&FD_CLOEXEC)==0);errno=0;CHECK(fcntl(executable,F_GETFD)==-1&&errno==EBADF);CHECK(s->pre_checks[slot]==10);CHECK(s->before_pid[slot]==getpid());
 checks+=queries(s,slot,index,10001+100*slot,20001+100*slot);
 s->child_checks[slot]=checks;s->exec_round[slot]=index+1;_exit(0);
}
static unsigned credentials(struct shared *s,unsigned slot,unsigned index,FILE *journal,int memory,int executable){
 unsigned checks=0,target=(index+slot)&1;cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(s->cpus[target],&affinity);CHECK(sched_setaffinity(0,sizeof(affinity),&affinity)==0);
 s->chosen[slot]=s->cpus[target];s->cpu_out[slot]=UINT_MAX;s->node_out[slot]=UINT_MAX;s->child_checks[slot]=0;s->pre_checks[slot]=0;s->exec_round[slot]=0;s->before_pid[slot]=0;
 pid_t child=fork();CHECK(child>=0);
 if(!child){
  checks=0;s->before_pid[slot]=getpid();unsigned uid[3]={10000+100*slot,10001+100*slot,0},gid[3]={20000+100*slot,20001+100*slot,0};
  CHECK(syscall(SYS_getresuid,s->before_uids[slot],s->before_uids[slot]+1,s->before_uids[slot]+2)==0);CHECK(!memcmp(uid,s->before_uids[slot],sizeof(uid)));
  CHECK(syscall(SYS_getresgid,s->before_gids[slot],s->before_gids[slot]+1,s->before_gids[slot]+2)==0);CHECK(!memcmp(gid,s->before_gids[slot],sizeof(gid)));
  char slot_text[16],round_text[32],fd_text[32],executable_text[32];snprintf(slot_text,sizeof(slot_text),"%u",slot);snprintf(round_text,sizeof(round_text),"%u",index);snprintf(fd_text,sizeof(fd_text),"%d",memory);
  snprintf(executable_text,sizeof(executable_text),"%d",executable);char *child_argv[]={"probe","--child",slot_text,round_text,fd_text,executable_text,NULL};
  errno=0;CHECK(syscall(SYS_execveat,executable,"",child_argv,environ,AT_EMPTY_PATH|0x80000000U)==-1&&errno==EINVAL);
  errno=0;CHECK(syscall(SYS_execve,"/rt-missing-executable",child_argv,environ)==-1&&errno==ENOENT);
  CHECK(syscall(SYS_getresuid,s->before_uids[slot],s->before_uids[slot]+1,s->before_uids[slot]+2)==0);CHECK(!memcmp(uid,s->before_uids[slot],sizeof(uid)));
  CHECK(syscall(SYS_getresgid,s->before_gids[slot],s->before_gids[slot]+1,s->before_gids[slot]+2)==0);CHECK(!memcmp(gid,s->before_gids[slot],sizeof(gid)));s->pre_checks[slot]=checks;
  syscall(SYS_execveat,executable,"",child_argv,environ,AT_EMPTY_PATH);atomic_store(&s->failure,1);_exit(2);
 }
 int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);CHECK(s->child_checks[slot]==117&&s->pre_checks[slot]==10&&s->child_pgrp[slot]==getpgrp()&&s->exec_round[slot]==index+1&&s->before_pid[slot]==child);checks+=s->child_checks[slot]+s->pre_checks[slot];s->visits[slot][target]++;
 fprintf(journal,"%u,%d,%d,%u,%u,%u,1,%u,%u,0\n",index,child,s->child_pgrp[slot],s->chosen[slot],s->child_checks[slot],s->pre_checks[slot],s->uids[slot][2],s->gids[slot][2]);
 CHECK(rendezvous(&s->gate));int same=1;
 for(unsigned other=0;other<2;other++){unsigned u[3]={10000+100*other,10001+100*other,10001+100*other};unsigned g[3]={20000+100*other,20001+100*other,20001+100*other};gid_t list[GROUP_CAPACITY];for(unsigned j=0;j<GROUP_CAPACITY;j++)list[j]=j<s->group_count[other]?s->expected_groups[other][j]:UINT_MAX;same&=!memcmp(s->uids[other],u,sizeof(u))&&!memcmp(s->gids[other],g,sizeof(g))&&!memcmp(s->groups[other],list,sizeof(list))&&s->chosen[other]==s->cpus[(index+other)&1]&&s->cpu_out[other]==s->chosen[other]&&s->node_out[other]==0;}
 CHECK(same);CHECK(rendezvous(&s->gate));return checks;
}
struct sibling_argument {struct shared *shared;unsigned slot;int output,memory;pid_t tid;unsigned last_checks,executed,descendant;};
static void *sibling(void *opaque){
 struct sibling_argument *argument=opaque;struct shared *s=argument->shared;unsigned slot=argument->slot,index=0,checks=0;argument->tid=syscall(SYS_gettid);
 if(argument->executed){if(argument->descendant){CHECK(slot==1&&argument->tid==getpid()&&getpid()==s->descendant_pid);CHECK(getpgrp()==s->leaders[slot]&&getsid(0)==s->leaders[slot]);CHECK(getppid()==s->parent&&atomic_load(&s->reaped[1]));s->descendant_exec_ns=now();atomic_store(&s->descendant_exec_done,1);}else{CHECK(slot==1&&argument->tid==getpid()&&getpid()==s->leaders[slot]&&s->initial_thread_tid[slot]!=getpid());s->thread_exec_ns[slot]=now();atomic_store(&s->thread_exec_done,1);}}else{CHECK(argument->tid!=getpid());s->initial_thread_tid[slot]=argument->tid;}
 unsigned expected_uid[3]={10000+100*slot,10001+100*slot,10001+100*slot},expected_gid[3]={20000+100*slot,20001+100*slot,20001+100*slot};gid_t expected_groups[GROUP_CAPACITY];for(unsigned i=0;i<GROUP_CAPACITY;i++)expected_groups[i]=i<65?s->expected_groups[slot][i]:UINT_MAX;
 while(!atomic_load(&s->stop)&&!atomic_load(&s->stop_thread[slot])){
  if(argument->descendant&&atomic_load(&s->exec_descendant)&&!atomic_load(&s->descendant_exec_done)){
   s->descendant_pre_exec_rounds=atomic_load(&s->thread_iterations[slot]);int executable=open("/probe",O_PATH|O_CLOEXEC);CHECK(executable>=0);CHECK(syscall(SYS_close_range,3u,~0u,CLOSE_RANGE_CLOEXEC)==0);CHECK(fcntl(argument->memory,F_SETFD,0)==0);CHECK(fcntl(argument->output,F_SETFD,0)==0);
   char memory_text[32],output_text[32],executable_text[32];snprintf(memory_text,sizeof(memory_text),"%d",argument->memory);snprintf(output_text,sizeof(output_text),"%d",argument->output);snprintf(executable_text,sizeof(executable_text),"%d",executable);char *args[]={"probe","--descendant-resume","1",memory_text,output_text,executable_text,NULL};syscall(SYS_execveat,executable,"",args,environ,AT_EMPTY_PATH);atomic_store(&s->failure,1);_exit(2);
  }
  if(slot==1&&argument->executed&&!argument->descendant&&atomic_load(&s->fork_survivor)){
   s->fork_before_rounds=atomic_load(&s->thread_iterations[slot]);pid_t child=fork();CHECK(child>=0);
   if(child==0){argument->descendant=1;argument->tid=syscall(SYS_gettid);s->descendant_pid=getpid();CHECK(argument->tid==s->descendant_pid&&s->descendant_pid!=s->leaders[slot]);CHECK(getpgrp()==s->leaders[slot]&&getsid(0)==s->leaders[slot]);atomic_store(&s->descendant_ready,1);}
   else{while(!atomic_load(&s->descendant_ready)&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))_exit(1);s->parent_exit_ns=now();_exit(0);}
  }
  if(argument->descendant&&!atomic_load(&s->descendant_adopted)&&getppid()==s->parent)atomic_store(&s->descendant_adopted,1);
  if(slot==1&&!argument->executed&&atomic_load(&s->exec_survivor)){
   CHECK(atomic_load(&s->leader_exit_ready[slot]));s->thread_pre_exec_rounds[slot]=atomic_load(&s->thread_iterations[slot]);int executable=open("/probe",O_PATH|O_CLOEXEC);CHECK(executable>=0);
   CHECK(syscall(SYS_close_range,3u,~0u,CLOSE_RANGE_CLOEXEC)==0);CHECK(fcntl(argument->memory,F_SETFD,0)==0);CHECK(fcntl(argument->output,F_SETFD,0)==0);
   char memory_text[32],output_text[32],executable_text[32];snprintf(memory_text,sizeof(memory_text),"%d",argument->memory);snprintf(output_text,sizeof(output_text),"%d",argument->output);snprintf(executable_text,sizeof(executable_text),"%d",executable);char *args[]={"probe","--thread-resume","1",memory_text,output_text,executable_text,NULL};syscall(SYS_execveat,executable,"",args,environ,AT_EMPTY_PATH);atomic_store(&s->failure,1);_exit(2);
  }
  index=atomic_load(&s->thread_iterations[slot]);checks=0;
  unsigned uid[3],gid[3],cpu=UINT_MAX,node=UINT_MAX;gid_t groups[GROUP_CAPACITY];for(unsigned i=0;i<GROUP_CAPACITY;i++)groups[i]=UINT_MAX;
  CHECK(personality(0xffffffffUL)==(int)(s->personality^(slot?0:UNAME26)));
  CHECK(syscall(SYS_getresuid,uid,uid+1,uid+2)==0);CHECK(!memcmp(uid,expected_uid,sizeof(uid)));
  CHECK(syscall(SYS_getresgid,gid,gid+1,gid+2)==0);CHECK(!memcmp(gid,expected_gid,sizeof(gid)));
  CHECK(syscall(SYS_getgroups,GROUP_CAPACITY,groups)==65);CHECK(!memcmp(groups,expected_groups,sizeof(groups)));
  unsigned target=s->cpus[(index+slot)&1];cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(target,&affinity);CHECK(sched_setaffinity(0,sizeof(affinity),&affinity)==0);
  CHECK(syscall(SYS_getcpu,&cpu,&node,NULL)==0);CHECK(cpu==target&&node==0);
  argument->last_checks=checks;atomic_fetch_add(&s->thread_iterations[slot],1);usleep(100);
 }
 if(!atomic_load(&s->leader_exit_ready[slot]))_exit(2);if(argument->descendant&&(getppid()!=s->parent||!atomic_load(&s->descendant_adopted)))_exit(2);uint64_t end=now();FILE *live=fdopen(argument->output,"w");if(!live)_exit(2);fprintf(live,"slot,pid,pgrp,iterations,begin_ns,end_ns,errors,CPU_A,CPU_B,visits_A,visits_B,leader_exec,shared_fs_after_exec,explicit_fs_split,manager_cleanup,initial_session,parent_group,final_session,session_move,credential_rounds,real_UID_pair,saved_UID_pair,group_replacements,final_group_count,thread_tid,thread_iterations,thread_checks,leader_exit_ns,thread_final_tid,thread_exec,thread_pre_exec_rounds,thread_exec_ns,descendant_pid,descendant_adopted,fork_before_rounds,parent_exit_ns,descendant_pre_exec_rounds,descendant_exec_ns,descendant_exec\n%u,%d,%d,%llu,%llu,%llu,0,%u,%u,%llu,%llu,1,1,1,0,%d,%d,%d,%u,%u,%u,%u,%u,%u,%d,%llu,%u,%llu,%d,%u,%llu,%llu,%d,%u,%llu,%llu,%llu,%llu,%u\n",slot,s->leaders[slot],getpgrp(),(unsigned long long)atomic_load(&s->iterations[slot]),(unsigned long long)s->begin_ns[slot],(unsigned long long)end,s->cpus[0],s->cpus[1],(unsigned long long)s->visits[slot][0],(unsigned long long)s->visits[slot][1],s->initial_sid,s->parent_pgrp,getsid(0),atomic_load(&s->session_moved[slot]),s->credential_rounds[slot],s->real_uid_rounds[slot],s->saved_uid_rounds[slot],s->group_replacements[slot],s->group_count[slot],s->initial_thread_tid[slot],(unsigned long long)atomic_load(&s->thread_iterations[slot]),argument->last_checks,(unsigned long long)s->leader_exit_ns[slot],argument->tid,argument->executed,(unsigned long long)s->thread_pre_exec_rounds[slot],(unsigned long long)s->thread_exec_ns[slot],argument->descendant?s->descendant_pid:0,argument->descendant?atomic_load(&s->descendant_adopted):0,argument->descendant?(unsigned long long)s->fork_before_rounds:0,argument->descendant?(unsigned long long)s->parent_exit_ns:0,argument->descendant?(unsigned long long)s->descendant_pre_exec_rounds:0,argument->descendant?(unsigned long long)s->descendant_exec_ns:0,argument->descendant?atomic_load(&s->descendant_exec_done):0);if(fclose(live))_exit(2);free(argument);return NULL;
}
static void leader(struct shared *s,unsigned slot,int memory,int fd,int output,int executable){
 unsigned index=64,checks=0;s->leaders[slot]=getpid();errno=0;CHECK(fcntl(executable,F_GETFD)==-1&&errno==EBADF);CHECK((fcntl(memory,F_GETFD)&FD_CLOEXEC)==0);CHECK(getpgrp()==getpid());
 CHECK(rendezvous(&s->gate));if(slot==0)CHECK(umask(077)==002);CHECK(rendezvous(&s->gate));if(slot==1)CHECK(umask(002)==077);CHECK(rendezvous(&s->gate));CHECK(umask(002)==002);CHECK(rendezvous(&s->gate));
 CHECK(unshare(CLONE_FS)==0);CHECK(rendezvous(&s->gate));
 struct sibling_argument *argument=calloc(1,sizeof(*argument));CHECK(argument!=NULL);argument->shared=s;argument->slot=slot;argument->output=output;argument->memory=memory;pthread_t thread;CHECK(pthread_create(&thread,NULL,sibling,argument)==0);while(!atomic_load(&s->thread_iterations[slot])&&!atomic_load(&s->failure))usleep(1000);
 for(;;){
  if(slot==0)s->done=atomic_load(&s->exit_leaders)||atomic_load(&s->stop);CHECK(rendezvous(&s->gate));if(s->done)break;
  if(atomic_load(&s->move_sessions)&&!atomic_load(&s->session_moved[slot])){CHECK(getpgrp()==getpid()&&getsid(0)==s->initial_sid);CHECK(setpgid(0,s->parent_pgrp)==0);CHECK(getpgrp()==s->parent_pgrp&&getpgrp()!=getpid());CHECK(setsid()==getpid());CHECK(getpgrp()==getpid()&&getsid(0)==getpid());atomic_store(&s->session_moved[slot],1);}
  index=64+atomic_load(&s->iterations[slot]);
  unsigned replacing=atomic_load(&s->session_moved[slot]),pair=(index+slot)&1,effective_uid=10001+100*slot,effective_gid=20001+100*slot;
  if(replacing){effective_uid=10000+100*slot+pair;effective_gid=20000+100*slot+!pair;CHECK(syscall(SYS_setresuid,-1,effective_uid,-1)==0);CHECK(syscall(SYS_setresgid,-1,effective_gid,-1)==0);}
  if(slot==0){CHECK(lseek(fd,0,SEEK_SET)==0);unsigned char dots[64];CHECK(syscall(SYS_getdents64,fd,dots,sizeof(dots))==48);s->saved=lseek(fd,0,SEEK_CUR);CHECK(s->saved>0);}
  CHECK(rendezvous(&s->gate));if(slot==1){CHECK(lseek(fd,0,SEEK_CUR)==s->saved);struct scan remaining=scan(fd,s->parent);CHECK(!remaining.errors&&remaining.tasks==1&&remaining.dots==0);s->end=lseek(fd,0,SEEK_CUR);CHECK(s->end>=s->saved);}
  CHECK(rendezvous(&s->gate));CHECK(lseek(fd,0,SEEK_CUR)==s->end);CHECK(rendezvous(&s->gate));
  if(slot==0)CHECK(umask(077)==002);CHECK(rendezvous(&s->gate));if(slot==1)CHECK(umask(002)==002);CHECK(rendezvous(&s->gate));if(slot==0)CHECK(umask(002)==077);CHECK(rendezvous(&s->gate));
  unsigned target=(index+slot)&1;cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(s->cpus[target],&affinity);CHECK(sched_setaffinity(0,sizeof(affinity),&affinity)==0);s->chosen[slot]=s->cpus[target];checks+=queries(s,slot,index,effective_uid,effective_gid);
  CHECK(rendezvous(&s->gate));int same=1;for(unsigned other=0;other<2;other++){unsigned u[3]={10000+100*other,s->expected_uid[other],10001+100*other},g[3]={20000+100*other,s->expected_gid[other],20001+100*other};gid_t list[GROUP_CAPACITY];for(unsigned j=0;j<GROUP_CAPACITY;j++)list[j]=j<s->group_count[other]?s->expected_groups[other][j]:UINT_MAX;same&=!memcmp(s->uids[other],u,sizeof(u))&&!memcmp(s->gids[other],g,sizeof(g))&&!memcmp(s->groups[other],list,sizeof(list))&&s->cpu_out[other]==s->cpus[(index+other)&1]&&s->node_out[other]==0;}
  CHECK(same);CHECK(rendezvous(&s->gate));if(replacing){s->credential_rounds[slot]++;if(pair)s->saved_uid_rounds[slot]++;else s->real_uid_rounds[slot]++;}s->visits[slot][target]++;atomic_fetch_add(&s->iterations[slot],1);atomic_store(&s->ready[slot],1);
 }
 s->leader_exit_ns[slot]=now();atomic_store(&s->leader_exit_ready[slot],1);pthread_exit(NULL);
}
static unsigned replace_groups(struct shared *s,unsigned slot,unsigned index){
 unsigned checks=0,base=30000+100*slot;static const unsigned counts[8]={0,2,31,32,33,63,64,65};unsigned count=counts[index&7];gid_t input[65];
 for(unsigned i=0;i<count;i++){input[i]=base+(count-1-i)/2;s->expected_groups[slot][i]=base+i/2;}
 CHECK(syscall(SYS_setresuid,-1,0,-1)==0);CHECK(setgroups(count,count?input:NULL)==0);CHECK(syscall(SYS_setresuid,-1,10001+100*slot,-1)==0);s->group_count[slot]=count;s->group_replacements[slot]++;return checks;
}
struct argument {struct shared *shared;unsigned slot;int fd;};
static void worker(struct shared *s,unsigned slot,int fd){
 unsigned index=0,checks=0;int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;
 alarm(45);CHECK(setpgid(0,0)==0);CHECK(getpgrp()==getpid());
 struct rt_cooperative_views views={0};if(compiled){CHECK(rt_cooperative_open(&views,"/task-manager.o")==0);CHECK(rt_cooperative_begin(&views,slot)==0);}
 unsigned assigned=s->personality^(slot?0:UNAME26);CHECK(personality(assigned)==(int)s->personality);
 FILE *out=fopen(slot?"/output/group-1.csv":"/output/group-0.csv","w");if(!out)_exit(2);FILE *journal=fopen(slot?"/output/descendants-1.csv":"/output/descendants-0.csv","w");if(!journal)_exit(2);fputs("round,pid,pgrp,selected_CPU,child_checks,pre_exec_checks,exec_completed,saved_UID,saved_GID,errors\n",journal);
 int memory=open(PROGRESS,O_RDWR);CHECK(memory>=0);int executable=open("/probe",O_PATH|O_CLOEXEC);CHECK(executable>=0);int retained_dir=fcntl(fd,F_DUPFD,3);CHECK(retained_dir>=0);int output=open(slot?"/output/live-1.csv":"/output/live-0.csv",O_CREAT|O_TRUNC|O_WRONLY,0644);CHECK(output>=0);gid_t assigned_groups[2]={30000+100*slot,30001+100*slot};CHECK(setgroups(2,assigned_groups)==0);CHECK(syscall(SYS_setresgid,20000+100*slot,20001+100*slot,0)==0);CHECK(syscall(SYS_setresuid,10000+100*slot,10001+100*slot,0)==0);
 fputs("case,checks,errors,shared_inode,shared_position,resume_cookie,duplicate_position,shared_mask,private_personality,private_credentials,shared_output_pages,selected_CPU,observed_CPU,node,UID_cross_first,UID_cross_second,UID_cross_third,GID_cross_first,GID_cross_second,GID_cross_third,group_count\n",out);
 for(index=0;index<64;index++){
  checks=0;if(slot==0)CHECK(umask(077)==002);struct stat st;CHECK(fstat(fd,&st)==0&&st.st_dev==s->device&&st.st_ino==s->inode&&S_ISDIR(st.st_mode));int alias=-1;
  if(slot==0){CHECK(lseek(fd,0,SEEK_SET)==0);unsigned char dots[64];CHECK(syscall(SYS_getdents64,fd,dots,sizeof(dots))==48);s->saved=lseek(fd,0,SEEK_CUR);CHECK(s->saved>0);}
  CHECK(rendezvous(&s->gate));
  if(slot==1){CHECK(umask(002)==077);CHECK(lseek(fd,0,SEEK_CUR)==s->saved);struct scan remaining=scan(fd,s->parent);CHECK(!remaining.errors&&remaining.tasks==1&&remaining.dots==0);s->end=lseek(fd,0,SEEK_CUR);CHECK(s->end>=s->saved);}
  CHECK(rendezvous(&s->gate));
  if(slot==0){CHECK(lseek(fd,0,SEEK_CUR)==s->end);CHECK(lseek(fd,s->saved,SEEK_SET)==s->saved);}
  CHECK(rendezvous(&s->gate));
  if(slot==1){struct scan resumed=scan(fd,s->parent);CHECK(!resumed.errors&&resumed.tasks==1&&resumed.dots==0);alias=dup(fd);CHECK(alias>=0);CHECK(lseek(alias,0,SEEK_SET)==0);}
  CHECK(rendezvous(&s->gate));
  if(slot==0){CHECK(lseek(fd,0,SEEK_CUR)==0);struct scan rewind=scan(fd,s->parent);CHECK(!rewind.errors&&rewind.tasks==1&&rewind.dots==2);}
  CHECK(rendezvous(&s->gate));
  if(slot==1){CHECK(lseek(fd,0,SEEK_CUR)==s->end);errno=0;CHECK(lseek(alias,-1,SEEK_SET)==-1&&errno==EINVAL);CHECK(lseek(fd,0,SEEK_CUR)==s->end);errno=0;CHECK(lseek(alias,0,314)==-1&&errno==EINVAL);CHECK(lseek(fd,0,SEEK_CUR)==s->end);CHECK(close(alias)==0);}
  CHECK(rendezvous(&s->gate));CHECK(umask(002)==002);CHECK(personality(0xffffffffUL)==(int)assigned);struct utsname identity={0};CHECK(uname(&identity)==0);CHECK((strncmp(identity.release,"2.6.",4)==0)==!!(assigned&UNAME26));CHECK(syscall(SYS_getuid)==getuid());CHECK(syscall(SYS_geteuid)==geteuid());checks+=replace_groups(s,slot,index);checks+=credentials(s,slot,index,journal,memory,executable);CHECK(rendezvous(&s->gate));
  fprintf(out,"%u,%u,0,1,1,1,1,1,1,1,1,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",index,checks,s->chosen[slot],s->cpu_out[slot],s->node_out[slot],s->uid_prefix[slot][0],s->uid_prefix[slot][1],s->uid_prefix[slot][2],s->gid_prefix[slot][0],s->gid_prefix[slot][1],s->gid_prefix[slot][2],s->group_count[slot]);
 }
 if(fclose(out)||fclose(journal))_exit(2);s->begin_ns[slot]=now();
 CHECK(syscall(SYS_close_range,3u,~0u,CLOSE_RANGE_CLOEXEC)==0);CHECK(fcntl(memory,F_SETFD,0)==0);CHECK(fcntl(retained_dir,F_SETFD,0)==0);CHECK(fcntl(output,F_SETFD,0)==0);
 char slot_text[16],memory_text[32],directory_text[32],output_text[32],executable_text[32];snprintf(slot_text,sizeof(slot_text),"%u",slot);snprintf(memory_text,sizeof(memory_text),"%d",memory);snprintf(directory_text,sizeof(directory_text),"%d",retained_dir);snprintf(output_text,sizeof(output_text),"%d",output);snprintf(executable_text,sizeof(executable_text),"%d",executable);char *args[]={"probe","--leader",slot_text,memory_text,directory_text,output_text,executable_text,NULL};syscall(SYS_execveat,executable,"",args,environ,AT_EMPTY_PATH);atomic_store(&s->failure,1);_exit(2);
}
static int start_worker(void *opaque){struct argument *a=opaque;worker(a->shared,a->slot,a->fd);return 1;}
static struct shared *progress(int writable){int fd=open(PROGRESS,writable?O_RDWR:O_RDONLY);if(fd<0)return MAP_FAILED;struct shared *s=mmap(NULL,4096,PROT_READ|(writable?PROT_WRITE:0),MAP_SHARED,fd,0);close(fd);return s;}
static int zombie(pid_t pid){char path[64],bytes[1024];snprintf(path,sizeof(path),"/proc/%d/stat",pid);int fd=open(path,O_RDONLY);if(fd<0)return 0;ssize_t n=read(fd,bytes,sizeof(bytes)-1);close(fd);if(n<=0)return 0;bytes[n]=0;char *end=strrchr(bytes,')');return end&&end[1]==' '&&end[2]=='Z';}
static int getters(void){puts("case,checks,errors");for(unsigned i=0;i<64;i++){if(syscall(SYS_getuid)!=getuid()||syscall(SYS_geteuid)!=geteuid())return 1;printf("%u,2,0\n",i);}return 0;}
int main(int argc,char **argv){
 if(argc==6&&(!strcmp(argv[1],"--thread-resume")||!strcmp(argv[1],"--descendant-resume"))){unsigned long values[4];for(unsigned i=0;i<4;i++){char *end;errno=0;values[i]=strtoul(argv[i+2],&end,10);if(errno||*end||values[i]>INT_MAX)return 2;}if(values[0]!=1)return 2;struct shared *s=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,values[1],0);if(s==MAP_FAILED)return 2;errno=0;if(fcntl(values[3],F_GETFD)!=-1||errno!=EBADF||(fcntl(values[1],F_GETFD)&FD_CLOEXEC)||(fcntl(values[2],F_GETFD)&FD_CLOEXEC))return 2;struct sibling_argument *argument=calloc(1,sizeof(*argument));if(!argument)return 2;argument->shared=s;argument->slot=1;argument->memory=values[1];argument->output=values[2];argument->executed=1;argument->descendant=!strcmp(argv[1],"--descendant-resume");sibling(argument);return 0;}
 if(argc==7&&!strcmp(argv[1],"--leader")){unsigned long values[5];for(unsigned i=0;i<5;i++){char *end;errno=0;values[i]=strtoul(argv[i+2],&end,10);if(errno||*end||values[i]>INT_MAX)return 2;}if(values[0]>1)return 2;struct shared *s=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,values[1],0);if(s==MAP_FAILED)return 2;leader(s,values[0],values[1],values[2],values[3],values[4]);}

 if(argc==6&&!strcmp(argv[1],"--child")){unsigned long values[4];for(unsigned i=0;i<4;i++){char *end;errno=0;values[i]=strtoul(argv[i+2],&end,10);if(errno||*end)return 2;}if(values[0]>1||values[1]>=UINT_MAX||values[2]>INT_MAX||values[3]>INT_MAX)return 2;struct shared *s=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,values[2],0);if(s==MAP_FAILED)return 2;after_exec(s,values[0],values[1],values[2],values[3]);}

 if(argc==2&&!strcmp(argv[1],"--move-sessions")){alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;atomic_store(&s->move_sessions,1);while((!atomic_load(&s->session_moved[0])||!atomic_load(&s->session_moved[1]))&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))return 1;puts("groups,sessions,checked_join_and_setsid,views_reselected,errors\n2,2,1,0,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--exit-leaders")){alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;atomic_store(&s->exit_leaders,1);while((!atomic_load(&s->leader_exit_ready[0])||!atomic_load(&s->leader_exit_ready[1])||!zombie(s->leaders[0])||!zombie(s->leaders[1]))&&!atomic_load(&s->failure))usleep(1000);uint64_t before[2]={atomic_load(&s->thread_iterations[0]),atomic_load(&s->thread_iterations[1])};while((atomic_load(&s->thread_iterations[0])<=before[0]||atomic_load(&s->thread_iterations[1])<=before[1])&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))return 1;puts("groups,leaders_zombie,siblings_progressed,views_reselected,errors\n2,2,2,0,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--state-getters")){mode_t original=umask(002),expected=002;int flags=personality(0xffffffffUL);if(flags<0)return 2;puts("case,checks,errors");for(unsigned i=0;i<64;i++){mode_t next=(i&1)?077:022;if(umask(next)!=expected||personality(0xffffffffUL)!=flags)return 1;expected=next;printf("%u,2,0\n",i);}return umask(original)!=expected;}
 if(argc==2&&!strcmp(argv[1],"--pinned-threads")){alarm(15);struct shared *s=progress(0);if(s==MAP_FAILED)return 2;for(unsigned slot=0;slot<2;slot++)if(!atomic_load(&s->leader_exit_ready[slot])||!zombie(s->leaders[slot]))return 2;uint64_t before[2]={atomic_load(&s->thread_iterations[0]),atomic_load(&s->thread_iterations[1])};while((atomic_load(&s->thread_iterations[0])<=before[0]||atomic_load(&s->thread_iterations[1])<=before[1])&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))return 1;puts("groups,leaders_zombie,siblings_progressed,views_reselected,errors\n2,2,2,0,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--stop-first-thread")){alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;if(!atomic_load(&s->parent_handoff_closed)||!atomic_load(&s->leader_exit_ready[0])||!atomic_load(&s->leader_exit_ready[1])||!zombie(s->leaders[0])||!zombie(s->leaders[1])||atomic_load(&s->reaped[0])||atomic_load(&s->stop_thread[1]))return 2;atomic_store(&s->stop_thread[0],1);while(!atomic_load(&s->reaped[0])&&!atomic_load(&s->failure))usleep(1000);uint64_t before=atomic_load(&s->thread_iterations[1]);while(atomic_load(&s->thread_iterations[1])<=before&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))return 1;puts("slot,reaped,survivor_progressed,parent_handoff_closed,views_reselected,errors\n0,1,1,1,0,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--survivor-thread")){alarm(15);struct shared *s=progress(0);if(s==MAP_FAILED)return 2;if(!atomic_load(&s->reaped[0])||atomic_load(&s->reaped[1])||!zombie(s->leaders[1]))return 2;uint64_t first=atomic_load(&s->thread_iterations[0]),before=atomic_load(&s->thread_iterations[1]);while(atomic_load(&s->thread_iterations[1])<=before&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure)||atomic_load(&s->thread_iterations[0])!=first)return 1;puts("exited_group_stable,survivor_progressed,views_reselected,errors\n1,1,0,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--exec-survivor")){alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;if(!atomic_load(&s->reaped[0])||atomic_load(&s->reaped[1])||!zombie(s->leaders[1])||atomic_load(&s->thread_exec_done))return 2;atomic_store(&s->exec_survivor,1);while(!atomic_load(&s->thread_exec_done)&&!atomic_load(&s->failure))usleep(1000);uint64_t before=atomic_load(&s->thread_iterations[1]);while(atomic_load(&s->thread_iterations[1])<=before&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))return 1;puts("exec_completed,tid_became_tgid,shared_state_preserved,views_reselected,errors\n1,1,1,0,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--fork-survivor")){alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;if(!atomic_load(&s->thread_exec_done)||!atomic_load(&s->reaped[0])||atomic_load(&s->reaped[1]))return 2;atomic_store(&s->fork_survivor,1);while((!atomic_load(&s->descendant_ready)||!atomic_load(&s->reaped[1])||!atomic_load(&s->descendant_adopted))&&!atomic_load(&s->failure))usleep(1000);uint64_t before=atomic_load(&s->thread_iterations[1]);while(atomic_load(&s->thread_iterations[1])<=before&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))return 1;puts("fork_completed,parent_reaped,child_adopted,child_progressed,views_reselected,errors\n1,1,1,1,0,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--exec-adopted")){alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;if(!atomic_load(&s->reaped[0])||!atomic_load(&s->reaped[1])||!atomic_load(&s->descendant_adopted)||atomic_load(&s->descendant_exec_done))return 2;atomic_store(&s->exec_descendant,1);while(!atomic_load(&s->descendant_exec_done)&&!atomic_load(&s->failure))usleep(1000);uint64_t before=atomic_load(&s->thread_iterations[1]);while(atomic_load(&s->thread_iterations[1])<=before&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure))return 1;puts("child_exec_completed,PID_preserved,group_session_preserved,views_reselected,errors\n1,1,1,0,0");return munmap(s,4096)?2:0;}
 if(argc==2&&!strcmp(argv[1],"--executed-survivor-progress")){alarm(15);struct shared *s=progress(0);if(s==MAP_FAILED)return 2;if(!atomic_load(&s->thread_exec_done)||!atomic_load(&s->descendant_exec_done)||!atomic_load(&s->reaped[0])||!atomic_load(&s->reaped[1])||!atomic_load(&s->descendant_adopted)||s->descendant_pid<=0||kill(s->descendant_pid,0))return 2;uint64_t first=atomic_load(&s->thread_iterations[0]),before=atomic_load(&s->thread_iterations[1]);while(atomic_load(&s->thread_iterations[1])<=before&&!atomic_load(&s->failure))usleep(1000);if(atomic_load(&s->failure)||atomic_load(&s->thread_iterations[0])!=first)return 1;puts("adopted_child_progressed,exited_group_stable,views_reselected,errors\n1,1,0,0");return munmap(s,4096)?2:0;}
 if(argc==3&&!strcmp(argv[1],"--snapshot")){struct shared *s=progress(0);if(s==MAP_FAILED)return 2;if(!atomic_load(&s->ready[0])||!atomic_load(&s->ready[1])||atomic_load(&s->failure))return 2;puts("slot,iterations,thread_iterations,read_ns");for(unsigned slot=0;slot<2;slot++)printf("%u,%llu,%llu,%llu\n",slot,(unsigned long long)atomic_load(&s->iterations[slot]),(unsigned long long)atomic_load(&s->thread_iterations[slot]),(unsigned long long)now());return munmap(s,4096)?2:0;}
 if(argc==2&&(!strcmp(argv[1],"--release")||!strcmp(argv[1],"--getters"))){if(getters())return 1;if(!strcmp(argv[1],"--release")){struct shared *s=progress(1);if(s==MAP_FAILED)return 2;atomic_store(&s->stop,1);if(munmap(s,4096))return 2;}return 0;}
 if(argc!=1)return 2;
 if(prctl(PR_SET_CHILD_SUBREAPER,1,0UL,0UL,0UL))return 2;alarm(60);int memory=open(PROGRESS,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);if(memory<0||ftruncate(memory,4096))return 2;struct shared *s=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,memory,0);if(s==MAP_FAILED||close(memory))return 2;pid_t initial_group=getpgrp(),initial_session=getsid(0);if(initial_session<0)return 2;if(initial_group!=getpid()&&setpgid(0,0))return 2;s->parent=getpid();s->parent_pgrp=getpgrp();s->initial_sid=getsid(0);if(s->initial_sid<0||s->parent_pgrp!=s->parent)return 2;fprintf(stderr,"RT_SESSION_PARENT pid=%d initial_pgrp=%d initial_sid=%d configured_pgrp=%d\n",s->parent,initial_group,initial_session,s->parent_pgrp);cpu_set_t allowed;if(sched_getaffinity(0,sizeof(allowed),&allowed))return 2;unsigned available=0;for(unsigned cpu=0;cpu<CPU_SETSIZE&&available<2;cpu++)if(CPU_ISSET(cpu,&allowed))s->cpus[available++]=cpu;if(available!=2)return 2;int original=personality(0xffffffffUL);if(original<0)return 2;s->personality=original;mode_t previous=umask(002);
 int fd=open("/proc/self/task",O_RDONLY|O_DIRECTORY|O_CLOEXEC);struct stat st;if(fd<0||fstat(fd,&st))return 2;s->device=st.st_dev;s->inode=st.st_ino;
 pthread_barrierattr_t attributes;if(pthread_barrierattr_init(&attributes)||pthread_barrierattr_setpshared(&attributes,PTHREAD_PROCESS_SHARED)||pthread_barrier_init(&s->gate,&attributes,2)||pthread_barrierattr_destroy(&attributes))return 2;
 struct rt_cooperative_views parent_views={0};int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;if(compiled&&rt_cooperative_open(&parent_views,"/task-manager.o"))return 2;
 pid_t children[2];void *stacks[2];struct argument args[2];
 for(unsigned slot=0;slot<2;slot++){stacks[slot]=mmap(NULL,1<<20,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);if(stacks[slot]==MAP_FAILED)return 2;args[slot]=(struct argument){s,slot,fd};children[slot]=clone(start_worker,(char*)stacks[slot]+(1<<20),CLONE_FS|SIGCHLD,&args[slot]);if(children[slot]<0)return 2;}
 if(compiled&&rt_cooperative_close(&parent_views))return 2;atomic_store(&s->parent_handoff_closed,1);
 while((!atomic_load(&s->ready[0])||!atomic_load(&s->ready[1]))&&!atomic_load(&s->failure))usleep(1000);
 unsigned errors=atomic_load(&s->failure);
 if(!errors){int ready=open("/output/ready-state",O_CREAT|O_WRONLY|O_CLOEXEC,0600);if(ready<0||close(ready))return 2;const char *text=getenv("RT_WORKLOAD_READY_FD");if(text){char *end;long descriptor=strtol(text,&end,10);int64_t pid=getpid();if(*end||descriptor<0||rt_view_write(descriptor,&pid,sizeof(pid))||close(descriptor))return 2;}while(!atomic_load(&s->stop)&&!atomic_load(&s->failure)){for(unsigned slot=0;slot<2;slot++){if(atomic_load(&s->reaped[slot]))continue;int status;pid_t child=waitpid(children[slot],&status,WNOHANG);if(child==children[slot]){if(!WIFEXITED(status)||WEXITSTATUS(status))atomic_store(&s->failure,1);atomic_store(&s->reaped[slot],1);}else if(child<0)atomic_store(&s->failure,1);}usleep(1000);}errors=atomic_load(&s->failure);}
 if(errors)for(unsigned slot=0;slot<2;slot++)if(!atomic_load(&s->reaped[slot]))kill(children[slot],SIGTERM);
 for(unsigned slot=0;slot<2;slot++){if(!atomic_load(&s->reaped[slot])){int status;if(waitpid(children[slot],&status,0)!=children[slot]||!WIFEXITED(status)||WEXITSTATUS(status))errors++;else atomic_store(&s->reaped[slot],1);}if(munmap(stacks[slot],1<<20))errors++;}
 if(s->descendant_pid>0){int status;if(waitpid(s->descendant_pid,&status,0)!=s->descendant_pid||!WIFEXITED(status)||WEXITSTATUS(status))errors++;}
 if(umask(previous)!=002||personality(0xffffffffUL)!=original)errors++;
 if(close(fd)||pthread_barrier_destroy(&s->gate)||munmap(s,4096))errors++;
 puts("cases,groups,shared_directory_description,resume_cookie_preserved,shared_filesystem_context,parent_state_preserved,errors");printf("64,2,1,1,1,1,%u\n",errors);return errors?1:0;
}
