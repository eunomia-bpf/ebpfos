// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int concurrent_exec(unsigned,unsigned);
#define RT_BORROWED_AFTER concurrent_exec
#define RT_BORROWED_MAIN retained_borrowed_main
#include "../borrowed-mm-exec-views-20261021/reader.c"
#undef RT_BORROWED_MAIN
struct concurrent_window {atomic_uint ready,before,prechecked,opened,after,read,parent_live,parent_checked,child_read,done;uint64_t values[2];};
_Static_assert(sizeof(struct concurrent_window)*170<=16384,"concurrent mm windows fit their file");
struct concurrent_context {struct concurrent_window*w;volatile uint64_t*private,*pages[2];atomic_uint child_ready,parent_ready,fatal,mapped[2],written[2],unmapped[2];unsigned sequence,slot;pid_t parent,pgrp;};
#ifndef RT_CONCURRENT_EXEC_READY
#define RT_CONCURRENT_EXEC_READY(context) 0
#endif
#ifndef RT_CONCURRENT_PARENT_AFTER
#define RT_CONCURRENT_PARENT_AFTER(context) 0
#endif
#ifndef RT_CONCURRENT_PREPARE
#define RT_CONCURRENT_PREPARE(context) 0
#endif
#ifndef RT_CONCURRENT_CLONE_FLAGS
#define RT_CONCURRENT_CLONE_FLAGS (CLONE_VM|SIGCHLD)
#endif
#ifndef RT_CONCURRENT_NEW_MM
#define RT_CONCURRENT_NEW_MM(sequence,slot) 0
#endif
#ifndef RT_CONCURRENT_PARENT_LIVE
#define RT_CONCURRENT_PARENT_LIVE(context) 0
#endif
#ifndef RT_CONCURRENT_CHILD_LIVE
#define RT_CONCURRENT_CHILD_LIVE(sequence,slot) 0
#endif
#define CONCURRENT_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"concurrent-mm seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static struct concurrent_window*concurrent_map(void)
{int fd=open("/concurrent-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;void*p=mmap(0,16384,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(close(fd))return MAP_FAILED;return p;}
static int concurrent_epoch(struct concurrent_context*c,atomic_uint*p,unsigned epoch)
{uint64_t start=now();while(atomic_load(p)<epoch){if(atomic_load(&c->fatal)||now()-start>5000000000ULL){atomic_store(&c->fatal,1);return 1;}sched_yield();}return 0;}
static int concurrent_mask(atomic_uint*p,unsigned bits)
{uint64_t start=now();while((atomic_load(p)&bits)!=bits){if(now()-start>5000000000ULL)return 1;sched_yield();}return 0;}
static uint64_t concurrent_pattern(struct concurrent_context*c,unsigned part,unsigned round,unsigned word)
{return wanted(c->sequence,c->slot)+400000+part*1000+round*4+word;}
static int concurrent_rounds(struct concurrent_context*c,unsigned part,unsigned*out_checks)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0,other=1-part;
 for(unsigned round=0;round<16;round++){
  volatile uint64_t*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CONCURRENT_CHECK("map participant scratch",p!=MAP_FAILED);if(p==MAP_FAILED)goto failed;
  p[0]=concurrent_pattern(c,part,round,0);p[511]=concurrent_pattern(c,part,round,1);c->pages[part]=p;atomic_store(&c->mapped[part],round+1);
  int failed=concurrent_epoch(c,&c->mapped[other],round+1);CONCURRENT_CHECK("both shared-mm mappings are live",!failed);if(failed)goto failed;
  volatile uint64_t*peer=c->pages[other];CONCURRENT_CHECK("read other process anonymous page",peer[0]==concurrent_pattern(c,other,round,0)&&peer[511]==concurrent_pattern(c,other,round,1));peer[1]=concurrent_pattern(c,part,round,2);atomic_store(&c->written[part],round+1);
  failed=concurrent_epoch(c,&c->written[other],round+1);CONCURRENT_CHECK("both processes wrote peer pages",!failed);if(failed)goto failed;
  CONCURRENT_CHECK("peer writes reached own page",p[1]==concurrent_pattern(c,other,round,2));CONCURRENT_CHECK("remove own scratch mapping",munmap((void*)p,4096)==0);atomic_store(&c->unmapped[part],round+1);
  failed=concurrent_epoch(c,&c->unmapped[other],round+1);CONCURRENT_CHECK("both owners removed their mappings",!failed);if(failed)goto failed;
 }
 *out_checks=checks;return errors?1:0;
failed:atomic_store(&c->fatal,1);*out_checks=checks;return 1;
}
static int concurrent_child(void*argument)
{
 struct concurrent_context*c=argument;unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0,round_checks=0;struct concurrent_window*w=c->w;
 CONCURRENT_CHECK("child has a distinct process ID",getpid()!=c->parent&&syscall(SYS_gettid)==getpid()&&getppid()==c->parent);CONCURRENT_CHECK("child creates its own process group",setpgid(0,0)==0&&getpgrp()==getpid());long before=active_locked_kb();CONCURRENT_CHECK("shared mm retains page locks",before==8);
 CONCURRENT_CHECK("initial private page is shared",c->private[0]==wanted(sequence,slot)+415000&&c->private[511]==wanted(sequence,slot)+415001);
 // The parent waits on atomics until these errno-producing checks complete.
 errno=0;int result=mprotect(borrowed_alias(slot,0),4096,PROT_READ),saved=errno;CONCURRENT_CHECK("shared mm retains old alias seal",result==-1&&saved==EPERM);errno=0;result=munmap(borrowed_alias(slot,1),4096);saved=errno;CONCURRENT_CHECK("shared mm retains new alias seal",result==-1&&saved==EPERM);
 c->private[0]=wanted(sequence,slot)+416000;c->private[511]=wanted(sequence,slot)+416001;atomic_store(&c->child_ready,1);
 CONCURRENT_CHECK("child completes shared-mm rounds",concurrent_rounds(c,1,&round_checks)==0);CONCURRENT_CHECK("parent publishes private-page update",concurrent_epoch(c,&c->parent_ready,1)==0);CONCURRENT_CHECK("parent writes reached child private view",c->private[0]==wanted(sequence,slot)+417000&&c->private[511]==wanted(sequence,slot)+417001);
 if(RT_CONCURRENT_EXEC_READY(c))return 1;
 w->values[slot]=wanted(sequence,slot)+430000;atomic_fetch_or(&w->before,1U<<slot);if(wait_bits(&w->before,3))return 1;for(unsigned j=0;j<2;j++)CONCURRENT_CHECK("both children publish before exec",w->values[j]==wanted(sequence,j)+430000);
 atomic_fetch_or(&w->prechecked,1U<<slot);if(wait_bits(&w->prechecked,3))return 1;long after=active_locked_kb();CONCURRENT_CHECK("shared mm stays locked before exec",after==before);
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%d,%u,%u,%u,%u,16,%ld,%ld\n",sequence,slot,getpid(),c->parent,getpgrp(),c->pgrp,getuid(),checks,errors,round_checks,before,after);if(lazy_log("/output/concurrent-before.csv",row,n,sizeof(row))||errors)return 1;
 char seq[24],part[24],pid[24],parent[24];snprintf(seq,sizeof(seq),"%u",sequence);snprintf(part,sizeof(part),"%u",slot);snprintf(pid,sizeof(pid),"%d",getpid());snprintf(parent,sizeof(parent),"%d",c->parent);char*args[]={"/shared-test","--concurrent-exec-child",seq,part,pid,parent,0};syscall(SYS_execve,args[0],args,environ);return 127;
}
static int concurrent_after_exec(char**argv)
{
 unsigned sequence=strtoul(argv[2],0,10),slot=strtoul(argv[3],0,10),checks=0,errors=0;pid_t oldpid=atoi(argv[4]),parent=atoi(argv[5]);
 if(RT_CONCURRENT_NEW_MM(sequence,slot))return 1;
 CONCURRENT_CHECK("exec keeps child identity and new group",getpid()==oldpid&&syscall(SYS_gettid)==oldpid&&getppid()==parent&&getpgrp()==oldpid);long before=active_locked_kb();CONCURRENT_CHECK("new child mm has no page locks",before==0);
 struct concurrent_window*all=concurrent_map();CONCURRENT_CHECK("reopen cross-version shared control",all!=MAP_FAILED);if(all==MAP_FAILED)return 1;struct concurrent_window*w=all+sequence;for(unsigned j=0;j<2;j++)CONCURRENT_CHECK("read both pre-exec shared writes",w->values[j]==wanted(sequence,j)+430000);
 volatile uint64_t*pages[2];for(unsigned i=0;i<2;i++){
  uint64_t*address=borrowed_alias(slot,i);pages[i]=mmap(address,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);CONCURRENT_CHECK("new mm replaces old alias address",pages[i]==address);if(pages[i]!=address)return 1;
  unsigned nonzero=0;for(unsigned j=0;j<512;j++)nonzero+=pages[i][j]!=0;CONCURRENT_CHECK("fresh child page is zero",!nonzero);pages[i][0]=wanted(sequence,slot)+432000+i;pages[i][511]=wanted(sequence,slot)+433000+i;CONCURRENT_CHECK("fresh child page writable",pages[i][0]==wanted(sequence,slot)+432000+i&&pages[i][511]==wanted(sequence,slot)+433000+i);
 }
 atomic_fetch_or(&w->opened,1U<<slot);if(wait_bits(&w->opened,3))return 1;w->values[slot]=wanted(sequence,slot)+431000;atomic_fetch_or(&w->after,1U<<slot);if(wait_bits(&w->after,3))return 1;for(unsigned j=0;j<2;j++)CONCURRENT_CHECK("both new images publish shared writes",w->values[j]==wanted(sequence,j)+431000);
 atomic_fetch_or(&w->read,1U<<slot);if(wait_bits(&w->parent_live,3)||wait_bits(&w->parent_checked,3))return 1;
 if(RT_CONCURRENT_CHILD_LIVE(sequence,slot))return 1;
 for(unsigned i=0;i<2;i++){
  CONCURRENT_CHECK("parent metadata operations leave child page intact",pages[i][0]==wanted(sequence,slot)+432000+i&&pages[i][511]==wanted(sequence,slot)+433000+i);CONCURRENT_CHECK("child page has no parent seal",mprotect((void*)pages[i],4096,PROT_READ)==0);CONCURRENT_CHECK("child page can restore writes",mprotect((void*)pages[i],4096,PROT_READ|PROT_WRITE)==0);CONCURRENT_CHECK("child removes fresh page",munmap((void*)pages[i],4096)==0);
 }
 long after=active_locked_kb();CONCURRENT_CHECK("new mm remains unlocked",after==before);atomic_fetch_or(&w->child_read,1U<<slot);CONCURRENT_CHECK("child drops shared control",munmap(all,16384)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),checks,errors,before,after);return lazy_log("/output/concurrent-after.csv",row,n,sizeof(row))||errors?1:0;
}
static int concurrent_exec(unsigned sequence,unsigned slot)
{
 unsigned checks=0,errors=0,round_checks=0;long before=active_locked_kb();CONCURRENT_CHECK("parent starts locked",before==8);
 struct concurrent_window*all=concurrent_map();CONCURRENT_CHECK("map parent shared control",all!=MAP_FAILED);if(all==MAP_FAILED)return 1;struct concurrent_window*w=all+sequence;
 void*stack=mmap(0,65536,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);CONCURRENT_CHECK("allocate distinct child stack",stack!=MAP_FAILED);if(stack==MAP_FAILED)return 1;volatile uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CONCURRENT_CHECK("allocate shared-mm private page",private!=MAP_FAILED);if(private==MAP_FAILED)return 1;private[0]=wanted(sequence,slot)+415000;private[511]=wanted(sequence,slot)+415001;
 struct concurrent_context context={.w=w,.private=private,.sequence=sequence,.slot=slot,.parent=getpid(),.pgrp=getpgrp()};atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 if(RT_CONCURRENT_PREPARE(&context))return 1;
 pid_t child=clone(concurrent_child,(char*)stack+65536,RT_CONCURRENT_CLONE_FLAGS,&context);CONCURRENT_CHECK("clone returns while child shares mm",child>0);if(child<0)return 1;
 CONCURRENT_CHECK("child is ready for concurrent calls",concurrent_epoch(&context,&context.child_ready,1)==0);CONCURRENT_CHECK("child changed parent private page",private[0]==wanted(sequence,slot)+416000&&private[511]==wanted(sequence,slot)+416001);
 CONCURRENT_CHECK("parent completes shared-mm rounds",concurrent_rounds(&context,0,&round_checks)==0);private[0]=wanted(sequence,slot)+417000;private[511]=wanted(sequence,slot)+417001;atomic_store(&context.parent_ready,1);
 if(concurrent_mask(&w->opened,1U<<slot))return 1;volatile uint64_t*scratch=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CONCURRENT_CHECK("parent maps while new child mm is live",scratch!=MAP_FAILED);if(scratch==MAP_FAILED)return 1;scratch[0]=434;scratch[511]=435;CONCURRENT_CHECK("parent live scratch is writable",scratch[0]==434&&scratch[511]==435);
 CONCURRENT_CHECK("old private page survives child exec",private[0]==wanted(sequence,slot)+417000&&private[511]==wanted(sequence,slot)+417001);for(unsigned i=0;i<2;i++){volatile uint64_t*p=borrowed_alias(slot,i);CONCURRENT_CHECK("old aliases survive while child replacements are live",p[0]==wanted(sequence,0)+(i?53000:43000)&&p[1]==wanted(sequence,1)+(i?53000:43000));}
 CONCURRENT_CHECK("parent locks survive concurrent child exec",active_locked_kb()==before);errno=0;int result=mprotect(borrowed_alias(slot,0),4096,PROT_READ),saved=errno;CONCURRENT_CHECK("old parent alias remains sealed",result==-1&&saved==EPERM);
 if(RT_CONCURRENT_PARENT_LIVE(&context))return 1;
 atomic_fetch_or(&w->parent_live,1U<<slot);if(wait_bits(&w->parent_live,3)||wait_bits(&w->read,3))return 1;for(unsigned j=0;j<2;j++)CONCURRENT_CHECK("parent reads both new-mm shared writes",w->values[j]==wanted(sequence,j)+431000);atomic_fetch_or(&w->parent_checked,1U<<slot);if(concurrent_mask(&w->child_read,1U<<slot))return 1;
 CONCURRENT_CHECK("parent removes live scratch",munmap((void*)scratch,4096)==0);int status=-1;CONCURRENT_CHECK("drain child with separate mm",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);CONCURRENT_CHECK("private page stays unchanged after child drain",private[0]==wanted(sequence,slot)+417000&&private[511]==wanted(sequence,slot)+417001);long after=active_locked_kb();CONCURRENT_CHECK("parent page locks remain intact",after==before);
 if(RT_CONCURRENT_PARENT_AFTER(&context))return 1;
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&w->done,3))return 1;CONCURRENT_CHECK("remove private page",munmap((void*)private,4096)==0);CONCURRENT_CHECK("remove child stack",munmap(stack,65536)==0);CONCURRENT_CHECK("remove parent control view",munmap(all,16384)==0);
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%u,16,%ld,%ld\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,round_checks,before,after);return lazy_log("/output/concurrent-parents.csv",row,n,sizeof(row))||errors?1:0;
}
#undef CONCURRENT_CHECK
static int concurrent_init(void)
{return lazy_init_file("/concurrent-stages",16384,0,0660)||lazy_init_file("/output/concurrent-before.csv",0,"sequence,slot,pid,parent,pgrp,parent_pgrp,uid,checks,errors,round_checks,rounds,before_kb,after_kb\n",0620)||lazy_init_file("/output/concurrent-after.csv",0,"sequence,slot,pid,parent,pgrp,uid,checks,errors,before_kb,after_kb\n",0620)||lazy_init_file("/output/concurrent-parents.csv",0,"sequence,slot,pid,child,pgrp,uid,checks,errors,round_checks,rounds,before_kb,after_kb\n",0620);}
static int concurrent_audit(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;struct concurrent_window*all=concurrent_map();if(all==MAP_FAILED)return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;atomic_uint*stages[]={&all[i].ready,&all[i].before,&all[i].prechecked,&all[i].opened,&all[i].after,&all[i].read,&all[i].parent_live,&all[i].parent_checked,&all[i].child_read,&all[i].done};for(unsigned j=0;j<10;j++)errors+=atomic_load(stages[j])!=expected;for(unsigned j=0;j<2;j++)errors+=all[i].values[j]!=(i<count?wanted(i,j)+431000:0);}
 printf("windows,participants,stages,rounds,errors\n%u,2,10,16,%d\n",count,errors);if(munmap(all,16384))return 1;return errors?1:0;
}
#ifndef RT_CONCURRENT_MAIN
#define RT_CONCURRENT_MAIN __wrap_main
#endif
int RT_CONCURRENT_MAIN(int argc,char**argv)
{if(argc==6&&!strcmp(argv[1],"--concurrent-exec-child"))return concurrent_after_exec(argv);if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_borrowed_main(argc,argv)||concurrent_init();if(argc==2&&!strcmp(argv[1],"--concurrent-audit"))return concurrent_audit();return retained_borrowed_main(argc,argv);}
