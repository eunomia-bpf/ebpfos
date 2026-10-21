// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/types.h>
static int active_parent_setup(unsigned,unsigned),active_child_setup(unsigned,unsigned),active_exec_ready(unsigned,unsigned),active_parent_done(unsigned,unsigned,pid_t);
#define RT_SURVIVING_PARENT_SETUP active_parent_setup
#define RT_SURVIVING_CHILD_SETUP active_child_setup
#define RT_SURVIVING_EXEC_READY active_exec_ready
#define RT_SURVIVING_PARENT_DONE active_parent_done
#define RT_SURVIVING_MAIN retained_surviving_main
#include "../surviving-exec-views-20261021/reader.c"
#undef RT_SURVIVING_MAIN
struct active_record {atomic_uint ready,tid,rounds,errors,exec_started,phase;};
_Static_assert(sizeof(struct active_record)*340<=8192,"active sibling records fit one shared file");
static struct active_record*active_all;
static struct active_record*active_map(void)
{int fd=open("/active-siblings",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;void*p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(close(fd))return MAP_FAILED;return p;}
static int active_parent_setup(unsigned sequence,unsigned slot)
{(void)sequence;(void)slot;active_all=active_map();return active_all==MAP_FAILED;}
static void*active_sibling(void*argument)
{
 struct active_record*r=argument;atomic_store(&r->tid,syscall(SYS_gettid));
 for(;;){
  atomic_store(&r->phase,1);volatile uint64_t*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(p==MAP_FAILED){atomic_fetch_add(&r->errors,1);return 0;}
  atomic_store(&r->phase,2);p[0]=0x72657461696eULL;p[511]=0x65706f6368ULL;
  if(p[0]!=0x72657461696eULL||p[511]!=0x65706f6368ULL)atomic_fetch_add(&r->errors,1);
  atomic_store(&r->phase,3);if(munmap((void*)p,4096)){atomic_fetch_add(&r->errors,1);return 0;}
  unsigned rounds=atomic_fetch_add(&r->rounds,1)+1;if(rounds>=16)atomic_store(&r->ready,1);
 }
}
static int active_child_setup(unsigned sequence,unsigned slot)
{pthread_t actor;return pthread_create(&actor,0,active_sibling,active_all+sequence*2+slot);}
static int active_exec_ready(unsigned sequence,unsigned slot)
{struct active_record*r=active_all+sequence*2+slot;if(wait_bits(&r->ready,1)||atomic_load(&r->errors))return 1;atomic_store(&r->exec_started,1);return 0;}
#ifndef RT_ACTIVE_AFTER
#define RT_ACTIVE_AFTER(sequence,slot) 0
#endif
static int active_parent_done(unsigned sequence,unsigned slot,pid_t child)
{
 struct active_record*r=active_all+sequence*2+slot;unsigned tid=atomic_load(&r->tid),rounds=atomic_load(&r->rounds),errors=atomic_load(&r->errors),phase=atomic_load(&r->phase),ready=atomic_load(&r->ready),started=atomic_load(&r->exec_started);
 errors+=!tid||tid==(unsigned)child||rounds<16||!started||ready!=1||phase<1||phase>3;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%d,%u,%u,%u,%u,%u,%u\n",sequence,slot,getpid(),child,tid,getpgrp(),getuid(),rounds,errors,phase,started,ready);
 int result=lazy_log("/output/active-siblings.csv",row,n,sizeof(row))||munmap(active_all,8192)||errors;return result?1:RT_ACTIVE_AFTER(sequence,slot);
}
static int active_init(void)
{return lazy_init_file("/active-siblings",8192,0,0660)||lazy_init_file("/output/active-siblings.csv",0,"sequence,slot,parent,child,tid,pgrp,uid,rounds,errors,phase,exec_started,ready\n",0620);}
static int active_audit(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;struct active_record*all=active_map();if(all==MAP_FAILED)return 1;
 for(unsigned i=0;i<340;i++){struct active_record*r=all+i;if(i<count*2)errors+=atomic_load(&r->ready)!=1||!atomic_load(&r->tid)||atomic_load(&r->rounds)<16||atomic_load(&r->errors)||atomic_load(&r->exec_started)!=1||atomic_load(&r->phase)<1||atomic_load(&r->phase)>3;else errors+=atomic_load(&r->ready)||atomic_load(&r->tid)||atomic_load(&r->rounds)||atomic_load(&r->errors)||atomic_load(&r->exec_started)||atomic_load(&r->phase);}
 printf("windows,participants,minimum_rounds,errors\n%u,2,16,%d\n",count,errors);if(munmap(all,8192))return 1;return errors?1:0;
}
int __wrap_main(int argc,char**argv)
{
 if(setenv("RT_FIXTURE_LIVE_LEADER","1",1))return 1;
 if(argc==2&&!strcmp(argv[1],"--surviving-init"))return surviving_init()||active_init();
 if(argc==2&&!strcmp(argv[1],"--active-audit"))return active_audit();
 return retained_surviving_main(argc,argv);
}
