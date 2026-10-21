// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int sealed_threads(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned,uint64_t**,uint64_t**);
#define RT_SEALEXEC_AFTER sealed_threads
#define RT_SEALEXEC_MAIN retained_sealexec_main
#include "../exec-sealed-views-20261021/reader.c"
#undef RT_SEALEXEC_AFTER
#undef RT_SEALEXEC_MAIN
#include <pthread.h>
#include "state.h"
#ifndef RT_THREADSEAL_AFTER
#define RT_THREADSEAL_AFTER(source,moved,oldshared,newshared,sequence,slot,inherited,controlled) 0
#endif
struct threadseal_context {uint64_t **source,**moved,*oldshared,*newshared,**inherited,**controlled;unsigned sequence,slot;struct threadseal_window*window;pid_t tid;};
#define THREADSEAL_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"threadseal seq %u slot %u tid %ld %s errno %d\n",sequence,slot,syscall(SYS_gettid),label,errno);}}while(0)
static void*sealed_worker(void*argument)
{
 struct threadseal_context*c=argument;unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;struct threadseal_window*w=c->window;
 c->tid=syscall(SYS_gettid);long before=locked_kb();THREADSEAL_CHECK("thread shares process lock accounting",before==8);THREADSEAL_CHECK("worker is a distinct thread",c->tid!=getpid());
 uint64_t*scratch=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);THREADSEAL_CHECK("thread creates private scratch",scratch!=MAP_FAILED);if(scratch==MAP_FAILED)return(void*)1;
 scratch[0]=wanted(sequence,slot)+346000;scratch[511]=wanted(sequence,slot)+347000;THREADSEAL_CHECK("thread scratch writable",scratch[0]==wanted(sequence,slot)+346000&&scratch[511]==wanted(sequence,slot)+347000);
 errno=0;int result=mprotect(c->controlled[0],4096,PROT_READ),saved=errno;THREADSEAL_CHECK("thread cannot change parent seal",result==-1&&saved==EPERM);
 errno=0;result=munmap(c->controlled[1],4096);saved=errno;THREADSEAL_CHECK("thread cannot remove parent seal",result==-1&&saved==EPERM);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return(void*)1;
 c->controlled[0][slot]=wanted(sequence,slot)+340000;c->controlled[1][slot]=wanted(sequence,slot)+341000;
 c->source[2][slot]=wanted(sequence,slot)+342000;c->source[3][slot]=wanted(sequence,slot)+343000;
 c->moved[2][slot]=wanted(sequence,slot)+344000;c->moved[3][slot]=wanted(sequence,slot)+345000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->parents,3))return(void*)1;
 for(unsigned j=0;j<2;j++){
  THREADSEAL_CHECK("thread sees both groups old shared writes",c->controlled[0][j]==wanted(sequence,j)+340000&&c->source[0][j]==c->controlled[0][j]&&c->moved[0][j]==c->controlled[0][j]&&c->oldshared[j]==c->controlled[0][j]&&c->inherited[0][j]==c->controlled[0][j]);
  THREADSEAL_CHECK("thread sees both groups new shared writes",c->controlled[1][j]==wanted(sequence,j)+341000&&c->source[1][j]==c->controlled[1][j]&&c->moved[1][j]==c->controlled[1][j]&&c->newshared[j]==c->controlled[1][j]&&c->inherited[1][j]==c->controlled[1][j]);
  THREADSEAL_CHECK("old private writes shared only within thread group",c->source[2][j]==wanted(sequence,j)+(j==slot?342000:43000)&&c->moved[2][j]==wanted(sequence,j)+(j==slot?344000:43000));
  THREADSEAL_CHECK("new private writes shared only within thread group",c->source[3][j]==wanted(sequence,j)+(j==slot?343000:53000)&&c->moved[3][j]==wanted(sequence,j)+(j==slot?345000:53000));
 }
 /* Both workers must finish reading shared state before either restores it. */
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&w->done,3))return(void*)1;
 c->controlled[0][slot]=wanted(sequence,slot)+43000;c->controlled[1][slot]=wanted(sequence,slot)+53000;
 c->source[2][slot]=wanted(sequence,slot)+95000;c->source[3][slot]=wanted(sequence,slot)+97000;c->moved[2][slot]=wanted(sequence,slot)+91000;c->moved[3][slot]=wanted(sequence,slot)+93000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return(void*)1;
 THREADSEAL_CHECK("thread scratch unchanged by shared writes",scratch[0]==wanted(sequence,slot)+346000&&scratch[511]==wanted(sequence,slot)+347000);
 THREADSEAL_CHECK("thread removes scratch",munmap(scratch,4096)==0);long after=locked_kb();THREADSEAL_CHECK("thread preserves process lock accounting",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,c->tid,getpid(),getpgrp(),getuid(),checks,errors,before,after);
 return(void*)(uintptr_t)(lazy_log("/output/threadseal-workers.csv",row,n,sizeof(row))||errors?1:0);
}
static int sealed_threads(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot,uint64_t**inherited,uint64_t**controlled)
{
 int fd=open("/threadseal-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct threadseal_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 struct threadseal_context context={source,moved,oldshared,newshared,inherited,controlled,sequence,slot,all+sequence,0};struct threadseal_window*w=context.window;unsigned checks=0,errors=0;long before=locked_kb();pthread_t worker;
 THREADSEAL_CHECK("parent original lock accounting",before==8);int result=pthread_create(&worker,0,sealed_worker,&context);THREADSEAL_CHECK("create worker sharing address space",result==0);if(result)return 1;
 if(wait_bits(&w->written,3))return 1;
 for(unsigned j=0;j<2;j++){
  THREADSEAL_CHECK("parent sees worker old shared writes",controlled[0][j]==wanted(sequence,j)+340000&&source[0][j]==controlled[0][j]&&moved[0][j]==controlled[0][j]&&oldshared[j]==controlled[0][j]&&inherited[0][j]==controlled[0][j]);
  THREADSEAL_CHECK("parent sees worker new shared writes",controlled[1][j]==wanted(sequence,j)+341000&&source[1][j]==controlled[1][j]&&moved[1][j]==controlled[1][j]&&newshared[j]==controlled[1][j]&&inherited[1][j]==controlled[1][j]);
  THREADSEAL_CHECK("parent shares old private copies with its worker",source[2][j]==wanted(sequence,j)+(j==slot?342000:43000)&&moved[2][j]==wanted(sequence,j)+(j==slot?344000:43000));
  THREADSEAL_CHECK("parent shares new private copies with its worker",source[3][j]==wanted(sequence,j)+(j==slot?343000:53000)&&moved[3][j]==wanted(sequence,j)+(j==slot?345000:53000));
 }
 atomic_fetch_or(&w->parents,1U<<slot);void*answer=(void*)1;THREADSEAL_CHECK("join successful worker",pthread_join(worker,&answer)==0&&answer==0);
 for(unsigned j=0;j<2;j++){
  THREADSEAL_CHECK("old shared state restored",controlled[0][j]==wanted(sequence,j)+43000&&source[0][j]==controlled[0][j]&&moved[0][j]==controlled[0][j]&&oldshared[j]==controlled[0][j]&&inherited[0][j]==controlled[0][j]);
  THREADSEAL_CHECK("new shared state restored",controlled[1][j]==wanted(sequence,j)+53000&&source[1][j]==controlled[1][j]&&moved[1][j]==controlled[1][j]&&newshared[j]==controlled[1][j]&&inherited[1][j]==controlled[1][j]);
  THREADSEAL_CHECK("private copies restored",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000)&&moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000)&&source[3][j]==wanted(sequence,j)+(j==slot?97000:53000)&&moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 errno=0;result=mprotect(controlled[0],4096,PROT_READ);int saved=errno;THREADSEAL_CHECK("worker preserves parent seal",result==-1&&saved==EPERM);
 errno=0;result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE);saved=errno;THREADSEAL_CHECK("worker preserves parent lock",result==-1&&saved==EBUSY);long after=locked_kb();THREADSEAL_CHECK("parent lock accounting unchanged",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),context.tid,getpgrp(),getuid(),checks,errors,before,after);
 if(lazy_log("/output/threadseal-parents.csv",row,n,sizeof(row))||munmap(all,4096)||errors)return 1;
 return RT_THREADSEAL_AFTER(source,moved,oldshared,newshared,sequence,slot,inherited,controlled);
}
#undef THREADSEAL_CHECK
static int threadseal_init(void)
{return lazy_init_file("/threadseal-stages",4096,0,0660)||lazy_init_file("/output/threadseal-parents.csv",0,"sequence,slot,pid,tid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620)||lazy_init_file("/output/threadseal-workers.csv",0,"sequence,slot,tid,tgid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int audit_threadseal(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;
 int fd=open("/threadseal-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct threadseal_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].parents)!=expected;errors+=atomic_load(&all[i].restored)!=expected;errors+=atomic_load(&all[i].done)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_THREADSEAL_MAIN
#define RT_THREADSEAL_MAIN __wrap_main
#endif
int RT_THREADSEAL_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--threadseal-init"))return threadseal_init();if(argc==2&&!strcmp(argv[1],"--threadseal-audit"))return audit_threadseal();return retained_sealexec_main(argc,argv);}
