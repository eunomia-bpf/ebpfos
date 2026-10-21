// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int last_threads(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned,uint64_t**,uint64_t**);
#define RT_THREADSEAL_AFTER last_threads
#define RT_THREADSEAL_MAIN retained_threadseal_main
#include "../threaded-sealed-views-20261021/reader.c"
#undef RT_THREADSEAL_AFTER
#undef RT_THREADSEAL_MAIN
#include "state.h"
#ifndef RT_LASTTHREAD_AFTER
#define RT_LASTTHREAD_AFTER(source,moved,oldshared,newshared,sequence,slot,inherited,controlled) 0
#endif
struct lastthread_context {uint64_t*source[4],*moved[4],*oldshared,*newshared,*inherited[2],*controlled[2];unsigned sequence,slot;pid_t parent;pthread_t leader;struct lastthread_window*window;};
#define LAST_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"lastthread seq %u slot %u tid %ld %s errno %d\n",sequence,slot,syscall(SYS_gettid),label,errno);}}while(0)
static long active_locked_kb(void)
{
 FILE*f=fopen("/proc/thread-self/status","r");if(!f)return -1;char line[256];long value=-1;
 while(fgets(line,sizeof(line),f)){if(sscanf(line,"VmLck: %ld kB",&value)==1)break;}
 if(ferror(f)||fclose(f))return -1;return value;
}
static int zombie_leader(void)
{
 char path[96];snprintf(path,sizeof(path),"/proc/%d/task/%d/stat",getpid(),getpid());uint64_t start=now();
 do{char buffer[1024];int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 1;ssize_t n=read(fd,buffer,sizeof(buffer)-1);if(close(fd)||n<=0)return 1;buffer[n]=0;char*p=strrchr(buffer,')');if(p&&p[1]==' '&&p[2]=='Z')return 0;sched_yield();}while(now()-start<5000000000ULL);
 return 1;
}
static void*last_worker(void*argument)
{
 struct lastthread_context*c=argument;unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;struct lastthread_window*w=c->window;void*answer=0;
 LAST_CHECK("join exited group leader",pthread_join(c->leader,&answer)==0);LAST_CHECK("leader exit result",answer==(void*)(uintptr_t)0x726574);
 LAST_CHECK("kernel leader is zombie",zombie_leader()==0);pid_t tid=syscall(SYS_gettid);LAST_CHECK("surviving worker keeps old process ID",tid!=getpid()&&getppid()==c->parent);
 long before=active_locked_kb();LAST_CHECK("forked worker inherits no page locks",before==0);
 uint64_t*scratch=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);LAST_CHECK("last worker creates scratch",scratch!=MAP_FAILED);if(scratch==MAP_FAILED)_exit(1);
 scratch[0]=wanted(sequence,slot)+354000;scratch[511]=wanted(sequence,slot)+355000;
 errno=0;int result=mprotect(c->controlled[0],4096,PROT_READ),saved=errno;LAST_CHECK("last worker inherits old seal",result==-1&&saved==EPERM);
 errno=0;result=munmap(c->controlled[1],4096);saved=errno;LAST_CHECK("last worker inherits new seal",result==-1&&saved==EPERM);
 errno=0;result=msync(c->source[0],4096,MS_SYNC|MS_INVALIDATE);LAST_CHECK("parent lock is not inherited",result==0);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))_exit(1);
 c->controlled[0][slot]=wanted(sequence,slot)+348000;c->controlled[1][slot]=wanted(sequence,slot)+349000;
 c->source[2][slot]=wanted(sequence,slot)+350000;c->source[3][slot]=wanted(sequence,slot)+351000;c->moved[2][slot]=wanted(sequence,slot)+352000;c->moved[3][slot]=wanted(sequence,slot)+353000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->parents,3))_exit(1);
 for(unsigned j=0;j<2;j++){
  LAST_CHECK("last workers share old state across groups",c->controlled[0][j]==wanted(sequence,j)+348000&&c->source[0][j]==c->controlled[0][j]&&c->moved[0][j]==c->controlled[0][j]&&c->oldshared[j]==c->controlled[0][j]&&c->inherited[0][j]==c->controlled[0][j]);
  LAST_CHECK("last workers share new state across groups",c->controlled[1][j]==wanted(sequence,j)+349000&&c->source[1][j]==c->controlled[1][j]&&c->moved[1][j]==c->controlled[1][j]&&c->newshared[j]==c->controlled[1][j]&&c->inherited[1][j]==c->controlled[1][j]);
  LAST_CHECK("child old private copies stay separate",c->source[2][j]==wanted(sequence,j)+(j==slot?350000:43000)&&c->moved[2][j]==wanted(sequence,j)+(j==slot?352000:43000));
  LAST_CHECK("child new private copies stay separate",c->source[3][j]==wanted(sequence,j)+(j==slot?351000:53000)&&c->moved[3][j]==wanted(sequence,j)+(j==slot?353000:53000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))_exit(1);
 c->controlled[0][slot]=wanted(sequence,slot)+43000;c->controlled[1][slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))_exit(1);
 for(unsigned j=0;j<2;j++){LAST_CHECK("last workers restore old shared values",c->controlled[0][j]==wanted(sequence,j)+43000);LAST_CHECK("last workers restore new shared values",c->controlled[1][j]==wanted(sequence,j)+53000);}
 LAST_CHECK("last worker scratch survives shared writes",scratch[0]==wanted(sequence,slot)+354000&&scratch[511]==wanted(sequence,slot)+355000);
 LAST_CHECK("last worker removes scratch",munmap(scratch,4096)==0);long after=active_locked_kb();LAST_CHECK("last worker remains unlocked",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%d,%u,%u,%u,%ld,%ld,Z\n",sequence,slot,tid,getpid(),getppid(),getpgrp(),getuid(),checks,errors,before,after);
 _exit(lazy_log("/output/lastthread-workers.csv",row,n,sizeof(row))||errors?1:0);
}
static int last_threads(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot,uint64_t**inherited,uint64_t**controlled)
{
 int fd=open("/lastthread-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct lastthread_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;struct lastthread_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();LAST_CHECK("parent original locks",before==8);pid_t parent=getpid(),child=fork();LAST_CHECK("fork child thread group",child>=0);if(child<0)return 1;
 if(!child){
  struct lastthread_context*c=calloc(1,sizeof(*c));if(!c)_exit(1);
  for(unsigned i=0;i<4;i++){c->source[i]=source[i];c->moved[i]=moved[i];}for(unsigned i=0;i<2;i++){c->inherited[i]=inherited[i];c->controlled[i]=controlled[i];}
  c->oldshared=oldshared;c->newshared=newshared;c->sequence=sequence;c->slot=slot;c->parent=parent;c->leader=pthread_self();c->window=w;pthread_t worker;
  if(pthread_create(&worker,0,last_worker,c))_exit(1);pthread_exit((void*)(uintptr_t)0x726574);
 }
 if(wait_bits(&w->written,3))return 1;
 for(unsigned j=0;j<2;j++){
  LAST_CHECK("parents see surviving workers old shared writes",controlled[0][j]==wanted(sequence,j)+348000&&source[0][j]==controlled[0][j]&&moved[0][j]==controlled[0][j]&&oldshared[j]==controlled[0][j]&&inherited[0][j]==controlled[0][j]);
  LAST_CHECK("parents see surviving workers new shared writes",controlled[1][j]==wanted(sequence,j)+349000&&source[1][j]==controlled[1][j]&&moved[1][j]==controlled[1][j]&&newshared[j]==controlled[1][j]&&inherited[1][j]==controlled[1][j]);
  LAST_CHECK("child writes do not change parent private copies",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000)&&moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000)&&source[3][j]==wanted(sequence,j)+(j==slot?97000:53000)&&moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 atomic_fetch_or(&w->parents,1U<<slot);int status=-1;LAST_CHECK("drain child after last worker completes",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 for(unsigned j=0;j<2;j++){LAST_CHECK("old shared values restored",controlled[0][j]==wanted(sequence,j)+43000&&oldshared[j]==controlled[0][j]);LAST_CHECK("new shared values restored",controlled[1][j]==wanted(sequence,j)+53000&&newshared[j]==controlled[1][j]);}
 errno=0;int result=mprotect(controlled[0],4096,PROT_READ),saved=errno;LAST_CHECK("parent seal survives child group exit",result==-1&&saved==EPERM);
 errno=0;result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE);saved=errno;LAST_CHECK("parent lock survives child group exit",result==-1&&saved==EBUSY);long after=locked_kb();LAST_CHECK("parent accounting preserved",after==before);
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&w->done,3))return 1;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,before,after);
 return lazy_log("/output/lastthread-parents.csv",row,n,sizeof(row))||munmap(all,4096)||errors?1:RT_LASTTHREAD_AFTER(source,moved,oldshared,newshared,sequence,slot,inherited,controlled);
}
#undef LAST_CHECK
static int lastthread_init(void)
{return lazy_init_file("/lastthread-stages",4096,0,0660)||lazy_init_file("/output/lastthread-parents.csv",0,"sequence,slot,pid,child,pgrp,uid,checks,errors,before_kb,after_kb\n",0620)||lazy_init_file("/output/lastthread-workers.csv",0,"sequence,slot,tid,tgid,ppid,pgrp,uid,checks,errors,before_kb,after_kb,leader_state\n",0620);}
static int audit_lastthread(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;
 int fd=open("/lastthread-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct lastthread_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].parents)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;errors+=atomic_load(&all[i].done)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,6,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_LASTTHREAD_MAIN
#define RT_LASTTHREAD_MAIN __wrap_main
#endif
int RT_LASTTHREAD_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--lastthread-init"))return lastthread_init();if(argc==2&&!strcmp(argv[1],"--lastthread-audit"))return audit_lastthread();return retained_threadseal_main(argc,argv);}
