// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int borrowed_exec(unsigned,unsigned);
#define RT_ACTIVE_AFTER borrowed_exec
#define __wrap_main retained_active_main
#include "../active-sibling-exec-views-20261021/reader.c"
#undef __wrap_main
struct borrowed_window {atomic_uint ready,before,prechecked,opened,after,read,done;uint64_t values[2];};
_Static_assert(sizeof(struct borrowed_window)*170<=8192,"borrowed address-space windows fit one file");
struct borrowed_context {struct borrowed_window*w;uint64_t*private;unsigned sequence,slot;pid_t parent;};
#define BORROW_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"borrowed-mm seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static struct borrowed_window*borrowed_map(void)
{int fd=open("/borrowed-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;void*p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(close(fd))return MAP_FAILED;return p;}
static int parent_waiting(pid_t parent)
{
 char path[96];snprintf(path,sizeof(path),"/proc/%d/task/%d/stat",parent,parent);uint64_t start=now();
 do{char buffer[1024];int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 1;ssize_t n=read(fd,buffer,sizeof(buffer)-1);if(close(fd)||n<=0)return 1;buffer[n]=0;char*p=strrchr(buffer,')');if(p&&p[1]==' '&&p[2]=='D')return 0;sched_yield();}while(now()-start<5000000000ULL);return 1;
}
static uint64_t*borrowed_alias(unsigned slot,unsigned index)
{return(void*)(uintptr_t)(0x4000000000ULL+slot*65536ULL+index*8192ULL);}
static int borrowed_child(void*argument)
{
 struct borrowed_context*c=argument;unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;struct borrowed_window*w=c->w;
 BORROW_CHECK("child is a distinct process",getpid()!=c->parent&&syscall(SYS_gettid)==getpid()&&getppid()==c->parent);
 BORROW_CHECK("parent waits for shared-mm child exec",parent_waiting(c->parent)==0);long before=active_locked_kb();BORROW_CHECK("shared mm retains parent locks",before==8);
 BORROW_CHECK("private page initially belongs to shared mm",c->private[0]==wanted(sequence,slot)+370000&&c->private[511]==wanted(sequence,slot)+371000);
 for(unsigned i=0;i<2;i++){uint64_t*p=borrowed_alias(slot,i);BORROW_CHECK("shared mm retains parent alias values",p[0]==wanted(sequence,0)+(i?53000:43000)&&p[1]==wanted(sequence,1)+(i?53000:43000));}
 errno=0;int result=mprotect(borrowed_alias(slot,0),4096,PROT_READ),saved=errno;BORROW_CHECK("shared mm retains old alias seal",result==-1&&saved==EPERM);
 errno=0;result=munmap(borrowed_alias(slot,1),4096);saved=errno;BORROW_CHECK("shared mm retains new alias seal",result==-1&&saved==EPERM);
 uint64_t*scratch=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);BORROW_CHECK("child creates shared-mm scratch",scratch!=MAP_FAILED);if(scratch==MAP_FAILED)return 1;scratch[0]=371;scratch[511]=373;BORROW_CHECK("child scratch writable",scratch[0]==371&&scratch[511]==373);BORROW_CHECK("child removes scratch",munmap(scratch,4096)==0);
 c->private[0]=wanted(sequence,slot)+372000;c->private[511]=wanted(sequence,slot)+373000;
 w->values[slot]=wanted(sequence,slot)+374000;atomic_fetch_or(&w->before,1U<<slot);if(wait_bits(&w->before,3))return 1;
 for(unsigned j=0;j<2;j++)BORROW_CHECK("both children publish before exec",w->values[j]==wanted(sequence,j)+374000);
 atomic_fetch_or(&w->prechecked,1U<<slot);if(wait_bits(&w->prechecked,3))return 1;long after=active_locked_kb();BORROW_CHECK("shared mm stays locked before exec",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld,D\n",sequence,slot,getpid(),c->parent,getpgrp(),getuid(),checks,errors,before,after);if(lazy_log("/output/borrowed-before.csv",row,n,sizeof(row))||errors)return 1;
 char seq[24],part[24],pid[24],parent[24];snprintf(seq,sizeof(seq),"%u",sequence);snprintf(part,sizeof(part),"%u",slot);snprintf(pid,sizeof(pid),"%d",getpid());snprintf(parent,sizeof(parent),"%d",c->parent);char*args[]={"/shared-test","--borrowed-exec-child",seq,part,pid,parent,0};syscall(SYS_execve,args[0],args,environ);return 127;
}
static int borrowed_after_exec(char**argv)
{
 unsigned sequence=strtoul(argv[2],0,10),slot=strtoul(argv[3],0,10),checks=0,errors=0;pid_t oldpid=atoi(argv[4]),parent=atoi(argv[5]);
 BORROW_CHECK("exec keeps child identity and parent",getpid()==oldpid&&syscall(SYS_gettid)==oldpid&&getppid()==parent);long before=active_locked_kb();BORROW_CHECK("new mm has no inherited page locks",before==0);
 struct borrowed_window*all=borrowed_map();BORROW_CHECK("new mm reopens shared state",all!=MAP_FAILED);if(all==MAP_FAILED)return 1;struct borrowed_window*w=all+sequence;
 for(unsigned j=0;j<2;j++)BORROW_CHECK("new mm reads both pre-exec shared writes",w->values[j]==wanted(sequence,j)+374000);
 for(unsigned i=0;i<2;i++){
  uint64_t*address=borrowed_alias(slot,i),*p=mmap(address,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);BORROW_CHECK("exec removed child alias",p==address);if(p!=address)return 1;
  unsigned nonzero=0;for(unsigned j=0;j<512;j++)nonzero+=p[j]!=0;BORROW_CHECK("new child alias page is zero",nonzero==0);p[0]=wanted(sequence,slot)+376000+i;p[511]=wanted(sequence,slot)+377000+i;BORROW_CHECK("new mm page is writable",p[0]==wanted(sequence,slot)+376000+i&&p[511]==wanted(sequence,slot)+377000+i);
  BORROW_CHECK("new child page has no parent seal",mprotect(p,4096,PROT_READ)==0);BORROW_CHECK("new child page can restore writes",mprotect(p,4096,PROT_READ|PROT_WRITE)==0);BORROW_CHECK("new child page can be removed",munmap(p,4096)==0);
 }
 atomic_fetch_or(&w->opened,1U<<slot);if(wait_bits(&w->opened,3))return 1;w->values[slot]=wanted(sequence,slot)+375000;atomic_fetch_or(&w->after,1U<<slot);if(wait_bits(&w->after,3))return 1;
 for(unsigned j=0;j<2;j++)BORROW_CHECK("new mm reads both post-exec writes",w->values[j]==wanted(sequence,j)+375000);
 atomic_fetch_or(&w->read,1U<<slot);if(wait_bits(&w->read,3))return 1;long after=active_locked_kb();BORROW_CHECK("new mm remains unlocked",after==before);BORROW_CHECK("new mm removes shared-state view",munmap(all,8192)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),checks,errors,before,after);return lazy_log("/output/borrowed-after.csv",row,n,sizeof(row))||errors?1:0;
}
#ifndef RT_BORROWED_AFTER
#define RT_BORROWED_AFTER(sequence,slot) 0
#endif
static int borrowed_exec(unsigned sequence,unsigned slot)
{
 unsigned checks=0,errors=0;long before=active_locked_kb();BORROW_CHECK("parent starts with page locks",before==8);
 struct borrowed_window*all=borrowed_map();BORROW_CHECK("parent maps shared control",all!=MAP_FAILED);if(all==MAP_FAILED)return 1;struct borrowed_window*w=all+sequence;
 void*stack=mmap(0,65536,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);BORROW_CHECK("parent allocates separate clone stack",stack!=MAP_FAILED);if(stack==MAP_FAILED)return 1;
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);BORROW_CHECK("parent allocates private page",private!=MAP_FAILED);if(private==MAP_FAILED)return 1;private[0]=wanted(sequence,slot)+370000;private[511]=wanted(sequence,slot)+371000;
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;struct borrowed_context context={.w=w,.private=private,.sequence=sequence,.slot=slot,.parent=getpid()};
 pid_t child=clone(borrowed_child,(char*)stack+65536,CLONE_VM|CLONE_VFORK|SIGCHLD,&context);BORROW_CHECK("clone returns after child releases mm",child>0);if(child<0)return 1;
 BORROW_CHECK("child writes private page through shared mm",private[0]==wanted(sequence,slot)+372000&&private[511]==wanted(sequence,slot)+373000);BORROW_CHECK("parent keeps locks after child exec",active_locked_kb()==before);
 int status=-1;BORROW_CHECK("drain child after exec",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 for(unsigned j=0;j<2;j++)BORROW_CHECK("parent sees both new-mm shared writes",w->values[j]==wanted(sequence,j)+375000);
 BORROW_CHECK("new child mm leaves parent private page intact",private[0]==wanted(sequence,slot)+372000&&private[511]==wanted(sequence,slot)+373000);
 for(unsigned i=0;i<2;i++){uint64_t*p=borrowed_alias(slot,i);BORROW_CHECK("new child mm leaves parent aliases intact",p[0]==wanted(sequence,0)+(i?53000:43000)&&p[1]==wanted(sequence,1)+(i?53000:43000));}
 errno=0;int result=mprotect(borrowed_alias(slot,0),4096,PROT_READ),saved=errno;BORROW_CHECK("parent alias seal survives shared-mm exec",result==-1&&saved==EPERM);long after=active_locked_kb();BORROW_CHECK("parent page lock accounting stays intact",after==before);
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&w->done,3))return 1;BORROW_CHECK("parent removes private page",munmap(private,4096)==0);BORROW_CHECK("parent removes clone stack",munmap(stack,65536)==0);BORROW_CHECK("parent removes control view",munmap(all,8192)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,before,after);int logged=lazy_log("/output/borrowed-parents.csv",row,n,sizeof(row))||errors;return logged?1:RT_BORROWED_AFTER(sequence,slot);
}
#undef BORROW_CHECK
static int borrowed_init(void)
{return lazy_init_file("/borrowed-stages",8192,0,0660)||lazy_init_file("/output/borrowed-before.csv",0,"sequence,slot,pid,parent,pgrp,uid,checks,errors,before_kb,after_kb,parent_state\n",0620)||lazy_init_file("/output/borrowed-after.csv",0,"sequence,slot,pid,parent,pgrp,uid,checks,errors,before_kb,after_kb\n",0620)||lazy_init_file("/output/borrowed-parents.csv",0,"sequence,slot,pid,child,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int borrowed_audit(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;struct borrowed_window*all=borrowed_map();if(all==MAP_FAILED)return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected||atomic_load(&all[i].before)!=expected||atomic_load(&all[i].prechecked)!=expected||atomic_load(&all[i].opened)!=expected||atomic_load(&all[i].after)!=expected||atomic_load(&all[i].read)!=expected||atomic_load(&all[i].done)!=expected;for(unsigned j=0;j<2;j++)errors+=all[i].values[j]!=(i<count?wanted(i,j)+375000:0);}
 printf("windows,participants,stages,errors\n%u,2,7,%d\n",count,errors);if(munmap(all,8192))return 1;return errors?1:0;
}
#ifndef RT_BORROWED_MAIN
#define RT_BORROWED_MAIN __wrap_main
#endif
int RT_BORROWED_MAIN(int argc,char**argv)
{
 if(argc==6&&!strcmp(argv[1],"--borrowed-exec-child"))return borrowed_after_exec(argv);
 if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_active_main(argc,argv)||borrowed_init();
 if(argc==2&&!strcmp(argv[1],"--borrowed-audit"))return borrowed_audit();
 return retained_active_main(argc,argv);
}
