// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct concurrent_context;
static int failed_exec_ready(struct concurrent_context*);
static int failed_parent_after(struct concurrent_context*);
#define RT_CONCURRENT_EXEC_READY failed_exec_ready
#define RT_CONCURRENT_PARENT_AFTER failed_parent_after
#define RT_CONCURRENT_MAIN retained_concurrent_main
#include "../concurrent-mm-exec-views-20261021/reader.c"
#undef RT_CONCURRENT_MAIN
#ifndef RT_FAILED_EXEC_BEFORE
#define RT_FAILED_EXEC_BEFORE(context) 0
#endif
#ifndef RT_FAILED_EXEC_AFTER
#define RT_FAILED_EXEC_AFTER(context) 0
#endif
#ifndef RT_FAILED_PARENT_AFTER
#define RT_FAILED_PARENT_AFTER(context) 0
#endif
#define FAILURE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"failed shared-mm exec seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int failed_exec_ready(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;pid_t pid=getpid();long before=active_locked_kb();
 if(RT_FAILED_EXEC_BEFORE(c))return 1;
 // The parent is waiting on stage bits; failed exec and libc use this TLS alone.
 const char*paths[]={"/missing-exec-input","/invalid-exec-input","/shared-test"};int expected[]={ENOENT,ENOEXEC,EFAULT};
 for(unsigned attempt=0;attempt<3;attempt++){
  char*normal[]={(char*)paths[attempt],0};char**arguments=attempt==2?(char**)(uintptr_t)1:normal;
  errno=0;long result=syscall(SYS_execve,paths[attempt],arguments,environ);int saved=errno;
  FAILURE_CHECK("exec fails before replacing mm",result==-1&&saved==expected[attempt]);
  FAILURE_CHECK("failed exec keeps child identity and group",getpid()==pid&&syscall(SYS_gettid)==pid&&getpgrp()==pid&&getppid()==c->parent);
  FAILURE_CHECK("failed exec preserves shared private page",c->private[0]==wanted(sequence,slot)+417000&&c->private[511]==wanted(sequence,slot)+417001);
  FAILURE_CHECK("failed exec preserves inherited page locks",before==8&&active_locked_kb()==before);
  for(unsigned i=0;i<2;i++){volatile uint64_t*p=borrowed_alias(slot,i);FAILURE_CHECK("failed exec preserves sealed alias contents",p[0]==wanted(sequence,0)+(i?53000:43000)&&p[1]==wanted(sequence,1)+(i?53000:43000));}
  errno=0;result=mprotect(borrowed_alias(slot,0),4096,PROT_READ);saved=errno;FAILURE_CHECK("failed exec leaves seal enforced",result==-1&&saved==EPERM);
  volatile uint64_t*scratch=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);FAILURE_CHECK("selected calls remain usable after failed exec",scratch!=MAP_FAILED);if(scratch==MAP_FAILED)return 1;
  scratch[0]=wanted(sequence,slot)+440000+attempt;FAILURE_CHECK("new anonymous mapping writable",scratch[0]==wanted(sequence,slot)+440000+attempt);c->private[1]=scratch[0];FAILURE_CHECK("remove scratch after failed exec",munmap((void*)scratch,4096)==0);
  char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%d,%ld\n",sequence,slot,pid,c->parent,getpgrp(),getuid(),attempt,expected[attempt],before);if(lazy_log("/output/failed-exec-attempts.csv",row,n,sizeof(row)))return 1;
 }
 if(RT_FAILED_EXEC_AFTER(c))return 1;
 long after=active_locked_kb();FAILURE_CHECK("failed attempts leave mm locked",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,pid,c->parent,getpgrp(),getuid(),checks,errors,before,after);return lazy_log("/output/failed-exec-children.csv",row,n,sizeof(row))||errors?1:0;
}
static int failed_parent_after(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;
 FAILURE_CHECK("failed exec shared writes survive successful exec",c->private[1]==wanted(sequence,slot)+440002);
 FAILURE_CHECK("parent keeps page locks after child drain",active_locked_kb()==8);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%u,%llu\n",sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,(unsigned long long)c->private[1]);int logged=lazy_log("/output/failed-exec-parents.csv",row,n,sizeof(row))||errors;return logged?1:RT_FAILED_PARENT_AFTER(c);
}
#undef FAILURE_CHECK
static int failed_exec_init(void)
{return lazy_init_file("/invalid-exec-input",32,"invalid executable\n",0755)||lazy_init_file("/output/failed-exec-attempts.csv",0,"sequence,slot,pid,parent,pgrp,uid,attempt,errno,locked_kb\n",0620)||lazy_init_file("/output/failed-exec-children.csv",0,"sequence,slot,pid,parent,pgrp,uid,checks,errors,before_kb,after_kb\n",0620)||lazy_init_file("/output/failed-exec-parents.csv",0,"sequence,slot,pid,pgrp,uid,checks,errors,value\n",0620);}
#ifndef RT_FAILED_MAIN
#define RT_FAILED_MAIN __wrap_main
#endif
int RT_FAILED_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_concurrent_main(argc,argv)||failed_exec_init();return retained_concurrent_main(argc,argv);}
