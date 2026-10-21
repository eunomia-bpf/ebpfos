// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int surviving_exec(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned,uint64_t**,uint64_t**);
#define RT_LASTTHREAD_AFTER surviving_exec
#define RT_LASTTHREAD_MAIN retained_lastthread_main
#include "../last-thread-views-20261021/reader.c"
#undef RT_LASTTHREAD_AFTER
#undef RT_LASTTHREAD_MAIN
#include "state.h"
#ifndef RT_SURVIVING_PARENT_SETUP
#define RT_SURVIVING_PARENT_SETUP(sequence,slot) 0
#define RT_SURVIVING_CHILD_SETUP(sequence,slot) 0
#define RT_SURVIVING_EXEC_READY(sequence,slot) 0
#define RT_SURVIVING_PARENT_DONE(sequence,slot,child) 0
#endif
struct surviving_context {uint64_t*source[4],*moved[4],*controlled[2];unsigned sequence,slot;pid_t parent;pthread_t leader;struct surviving_window*window;int live_leader;atomic_uint leader_ready;};
#define SURVIVE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"surviving-exec seq %u slot %u tid %ld %s errno %d\n",sequence,slot,syscall(SYS_gettid),label,errno);}}while(0)
static struct surviving_window*surviving_map(void)
{int fd=open("/surviving-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;void*p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(close(fd))return MAP_FAILED;return p;}
static int after_worker_exec(char**argv)
{
 unsigned sequence=strtoul(argv[2],0,10),slot=strtoul(argv[3],0,10),checks=0,errors=0;pid_t oldtid=atoi(argv[4]),oldtgid=atoi(argv[5]),parent=atoi(argv[6]);uint64_t*address[2]={(void*)(uintptr_t)strtoull(argv[7],0,10),(void*)(uintptr_t)strtoull(argv[8],0,10)};
 SURVIVE_CHECK("exec takes the former leader process ID",getpid()==oldtgid&&syscall(SYS_gettid)==oldtgid&&oldtid!=oldtgid);SURVIVE_CHECK("exec keeps original parent",getppid()==parent);
 long before=active_locked_kb();SURVIVE_CHECK("exec image has no page locks",before==0);
 struct surviving_window*all=surviving_map();SURVIVE_CHECK("reopen shared state after exec",all!=MAP_FAILED);if(all==MAP_FAILED)return 1;struct surviving_window*w=all+sequence;
 for(unsigned j=0;j<2;j++)SURVIVE_CHECK("new image sees both pre-exec shared writes",w->values[j]==wanted(sequence,j)+358000);
 for(unsigned i=0;i<2;i++){
  uint64_t*p=mmap(address[i],4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);SURVIVE_CHECK("exec removed sealed alias",p==address[i]);if(p!=address[i])return 1;
  unsigned nonzero=0;for(unsigned j=0;j<512;j++)nonzero+=p[j]!=0;SURVIVE_CHECK("fresh former-alias page is zero",nonzero==0);
  p[0]=wanted(sequence,slot)+360000+i;p[511]=wanted(sequence,slot)+361000+i;SURVIVE_CHECK("new page is writable",p[0]==wanted(sequence,slot)+360000+i&&p[511]==wanted(sequence,slot)+361000+i);
  SURVIVE_CHECK("new image page has no inherited seal",mprotect(p,4096,PROT_READ)==0);SURVIVE_CHECK("new image page can restore writes",mprotect(p,4096,PROT_READ|PROT_WRITE)==0);SURVIVE_CHECK("new image page can be removed",munmap(p,4096)==0);
 }
 atomic_fetch_or(&w->opened,1U<<slot);if(wait_bits(&w->opened,3))return 1;
 w->values[slot]=wanted(sequence,slot)+359000;atomic_fetch_or(&w->after,1U<<slot);if(wait_bits(&w->after,3))return 1;
 for(unsigned j=0;j<2;j++)SURVIVE_CHECK("both new images publish shared writes",w->values[j]==wanted(sequence,j)+359000);
 atomic_fetch_or(&w->read,1U<<slot);if(wait_bits(&w->read,3))return 1;
 long after=active_locked_kb();SURVIVE_CHECK("new image stays unlocked",after==before);SURVIVE_CHECK("new image drops shared view",munmap(all,8192)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%ld,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,syscall(SYS_gettid),getpid(),getppid(),getpgrp(),getuid(),checks,errors,before,after);
 return lazy_log("/output/surviving-after.csv",row,n,sizeof(row))||errors?1:0;
}
static int live_leader_sleeping(void)
{
 char path[96];snprintf(path,sizeof(path),"/proc/%d/task/%d/stat",getpid(),getpid());uint64_t start=now();
 do{char buffer[1024];int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 1;ssize_t n=read(fd,buffer,sizeof(buffer)-1);if(close(fd)||n<=0)return 1;buffer[n]=0;char*p=strrchr(buffer,')');if(p&&p[1]==' '&&p[2]=='S')return 0;sched_yield();}while(now()-start<5000000000ULL);
 return 1;
}
static void*exec_surviving_worker(void*argument)
{
 struct surviving_context*c=argument;unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;struct surviving_window*w=c->window;void*answer=0;
 if(c->live_leader){SURVIVE_CHECK("leader reached live wait",wait_bits(&c->leader_ready,1)==0);SURVIVE_CHECK("leader is sleeping before worker exec",live_leader_sleeping()==0);SURVIVE_CHECK("live leader still exists",pthread_kill(c->leader,0)==0);}
 else{SURVIVE_CHECK("join exited child leader",pthread_join(c->leader,&answer)==0);SURVIVE_CHECK("leader exit result",answer==(void*)(uintptr_t)0x726574);SURVIVE_CHECK("leader is a zombie before exec",zombie_leader()==0);}
 pid_t tid=syscall(SYS_gettid),tgid=getpid();SURVIVE_CHECK("worker has its own thread ID",tid!=tgid&&getppid()==c->parent);long before=active_locked_kb();SURVIVE_CHECK("worker inherited no locks",before==0);
 uint64_t*scratch=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);SURVIVE_CHECK("worker allocates scratch",scratch!=MAP_FAILED);if(scratch==MAP_FAILED)_exit(1);scratch[0]=wanted(sequence,slot)+362000;SURVIVE_CHECK("worker scratch writable",scratch[0]==wanted(sequence,slot)+362000);SURVIVE_CHECK("worker drops scratch",munmap(scratch,4096)==0);
 errno=0;int result=mprotect(c->controlled[0],4096,PROT_READ),saved=errno;SURVIVE_CHECK("worker inherits old alias seal",result==-1&&saved==EPERM);errno=0;result=munmap(c->controlled[1],4096);saved=errno;SURVIVE_CHECK("worker inherits new alias seal",result==-1&&saved==EPERM);
 for(unsigned j=0;j<2;j++)SURVIVE_CHECK("child private copies match parent before exec",c->source[2][j]==wanted(sequence,j)+(j==slot?95000:43000)&&c->moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000)&&c->source[3][j]==wanted(sequence,j)+(j==slot?97000:53000)&&c->moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 w->values[slot]=wanted(sequence,slot)+358000;atomic_fetch_or(&w->before,1U<<slot);if(wait_bits(&w->before,3))_exit(1);
 for(unsigned j=0;j<2;j++)SURVIVE_CHECK("both workers write shared state before exec",w->values[j]==wanted(sequence,j)+358000);
 atomic_fetch_or(&w->prechecked,1U<<slot);if(wait_bits(&w->prechecked,3))_exit(1);
 long after=active_locked_kb();SURVIVE_CHECK("worker stays unlocked before exec",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%d,%u,%u,%u,%ld,%ld,%c\n",sequence,slot,tid,tgid,getppid(),getpgrp(),getuid(),checks,errors,before,after,c->live_leader?'S':'Z');if(lazy_log("/output/surviving-before.csv",row,n,sizeof(row))||errors)_exit(1);
 if(RT_SURVIVING_EXEC_READY(sequence,slot))_exit(1);
 char seq[24],part[24],oldtid[24],oldtgid[24],parent[24],oldaddr[32],newaddr[32];snprintf(seq,sizeof(seq),"%u",sequence);snprintf(part,sizeof(part),"%u",slot);snprintf(oldtid,sizeof(oldtid),"%d",tid);snprintf(oldtgid,sizeof(oldtgid),"%d",tgid);snprintf(parent,sizeof(parent),"%d",c->parent);snprintf(oldaddr,sizeof(oldaddr),"%llu",(unsigned long long)(uintptr_t)c->controlled[0]);snprintf(newaddr,sizeof(newaddr),"%llu",(unsigned long long)(uintptr_t)c->controlled[1]);char*args[]={"/shared-test","--surviving-exec-child",seq,part,oldtid,oldtgid,parent,oldaddr,newaddr,0};syscall(SYS_execve,args[0],args,environ);_exit(127);
}
static int surviving_exec(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot,uint64_t**inherited,uint64_t**controlled)
{
 struct surviving_window*all=surviving_map();if(all==MAP_FAILED)return 1;struct surviving_window*w=all+sequence;unsigned checks=0,errors=0;long before=locked_kb();SURVIVE_CHECK("parent original locks",before==8);
 if(RT_SURVIVING_PARENT_SETUP(sequence,slot))return 1;
 w->values[slot]=wanted(sequence,slot)+356000;atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 pid_t parent=getpid(),child=fork();SURVIVE_CHECK("fork child for surviving exec",child>=0);if(child<0)return 1;
 if(!child){struct surviving_context*c=calloc(1,sizeof(*c));if(!c)_exit(1);for(unsigned i=0;i<4;i++){c->source[i]=source[i];c->moved[i]=moved[i];}for(unsigned i=0;i<2;i++)c->controlled[i]=controlled[i];c->sequence=sequence;c->slot=slot;c->parent=parent;c->leader=pthread_self();c->window=w;c->live_leader=getenv("RT_FIXTURE_LIVE_LEADER")!=0;if(RT_SURVIVING_CHILD_SETUP(sequence,slot))_exit(1);pthread_t worker;if(pthread_create(&worker,0,exec_surviving_worker,c))_exit(1);if(c->live_leader){atomic_store(&c->leader_ready,1);for(;;)pause();}pthread_exit((void*)(uintptr_t)0x726574);}
 int status=-1;SURVIVE_CHECK("drain execed surviving worker",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 for(unsigned j=0;j<2;j++){
  SURVIVE_CHECK("parents see both new-image writes",w->values[j]==wanted(sequence,j)+359000);
  SURVIVE_CHECK("old parent shared state remains",controlled[0][j]==wanted(sequence,j)+43000&&source[0][j]==controlled[0][j]&&moved[0][j]==controlled[0][j]&&oldshared[j]==controlled[0][j]&&inherited[0][j]==controlled[0][j]);
  SURVIVE_CHECK("new parent shared state remains",controlled[1][j]==wanted(sequence,j)+53000&&source[1][j]==controlled[1][j]&&moved[1][j]==controlled[1][j]&&newshared[j]==controlled[1][j]&&inherited[1][j]==controlled[1][j]);
  SURVIVE_CHECK("parent private copies remain",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000)&&moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000)&&source[3][j]==wanted(sequence,j)+(j==slot?97000:53000)&&moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 errno=0;int result=mprotect(controlled[0],4096,PROT_READ),saved=errno;SURVIVE_CHECK("parent seal survives worker exec",result==-1&&saved==EPERM);errno=0;result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE);saved=errno;SURVIVE_CHECK("parent lock survives worker exec",result==-1&&saved==EBUSY);long after=locked_kb();SURVIVE_CHECK("parent accounting preserved",after==before);
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&w->done,3))return 1;
 if(RT_SURVIVING_PARENT_DONE(sequence,slot,child))return 1;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,before,after);return lazy_log("/output/surviving-parents.csv",row,n,sizeof(row))||munmap(all,8192)||errors?1:0;
}
#undef SURVIVE_CHECK
static int surviving_init(void)
{return lazy_init_file("/surviving-stages",8192,0,0660)||lazy_init_file("/output/surviving-parents.csv",0,"sequence,slot,pid,child,pgrp,uid,checks,errors,before_kb,after_kb\n",0620)||lazy_init_file("/output/surviving-before.csv",0,"sequence,slot,tid,tgid,ppid,pgrp,uid,checks,errors,before_kb,after_kb,leader_state\n",0620)||lazy_init_file("/output/surviving-after.csv",0,"sequence,slot,tid,tgid,ppid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int audit_surviving(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;struct surviving_window*all=surviving_map();if(all==MAP_FAILED)return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].before)!=expected;errors+=atomic_load(&all[i].prechecked)!=expected;errors+=atomic_load(&all[i].opened)!=expected;errors+=atomic_load(&all[i].after)!=expected;errors+=atomic_load(&all[i].read)!=expected;errors+=atomic_load(&all[i].done)!=expected;for(unsigned j=0;j<2;j++)errors+=all[i].values[j]!=(i<count?wanted(i,j)+359000:0);}
 printf("windows,participants,stages,errors\n%u,2,7,%d\n",count,errors);if(munmap(all,8192))return 1;return errors?1:0;
}
#ifndef RT_SURVIVING_MAIN
#define RT_SURVIVING_MAIN __wrap_main
#endif
int RT_SURVIVING_MAIN(int argc,char**argv)
{if(argc==9&&!strcmp(argv[1],"--surviving-exec-child"))return after_worker_exec(argv);if(argc==2&&!strcmp(argv[1],"--surviving-init"))return surviving_init();if(argc==2&&!strcmp(argv[1],"--surviving-audit"))return audit_surviving();return retained_lastthread_main(argc,argv);}
