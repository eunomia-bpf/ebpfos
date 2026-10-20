// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int fork_locked(uint64_t**,uint64_t**,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_LOCKED_FORK fork_locked
#define RT_LOCKED_MAIN retained_locked_main
#include "../locked-mapping-views-20261020/reader.c"
#undef RT_LOCKED_FORK
#undef RT_LOCKED_MAIN
#include "state.h"
static struct lockfork_window*lockfork_stages(void)
{
 int fd=open("/lockfork-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
#define LOCKFORK_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"lockfork seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int child_locked(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*oldreadonly,
                         uint64_t*newshared,uint64_t*newreadonly,struct lockfork_window*w,unsigned sequence,unsigned slot,int ready,int release)
{
 unsigned checks=0,errors=0;long before=locked_kb();
 LOCKFORK_CHECK("child has no inherited page locks",before==0);
 LOCKFORK_CHECK("child shared invalidation succeeds",msync(source[0],4096,MS_SYNC|MS_INVALIDATE)==0);
 LOCKFORK_CHECK("child private invalidation succeeds",msync(moved[3],4096,MS_SYNC|MS_INVALIDATE)==0);
 LOCKFORK_CHECK("child locks shared page",mlock(source[0],4096)==0);
 LOCKFORK_CHECK("child locks private page",mlock(moved[3],4096)==0);
 long during=locked_kb();LOCKFORK_CHECK("child accounts for own locks",during==8);
 errno=0;int result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE),saved=errno;
 LOCKFORK_CHECK("child locked shared invalidation refused",result==-1&&saved==EBUSY);
 errno=0;result=msync(moved[3],4096,MS_SYNC|MS_INVALIDATE);saved=errno;
 LOCKFORK_CHECK("child locked private invalidation refused",result==-1&&saved==EBUSY);
 LOCKFORK_CHECK("child unlocks shared page",munlock(source[0],4096)==0);
 LOCKFORK_CHECK("child retains one page lock",locked_kb()==4);
 LOCKFORK_CHECK("child unlocked invalidation succeeds",msync(source[0],4096,MS_SYNC|MS_INVALIDATE)==0);
 uint64_t*temporary=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 LOCKFORK_CHECK("child compiled mapping",temporary!=MAP_FAILED);if(temporary==MAP_FAILED)return 252;
 temporary[0]=wanted(sequence,slot);LOCKFORK_CHECK("child mapping contents",temporary[0]==wanted(sequence,slot));
 source[2][slot]=wanted(sequence,slot)+123000;moved[3][slot]=wanted(sequence,slot)+121000;
 source[0][slot]=wanted(sequence,slot)+117000;source[1][slot]=wanted(sequence,slot)+119000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 253;
 for(unsigned j=0;j<2;j++){
  LOCKFORK_CHECK("children share old file data",source[0][j]==wanted(sequence,j)+117000&&oldshared[j]==wanted(sequence,j)+117000&&oldreadonly[j]==wanted(sequence,j)+117000);
  LOCKFORK_CHECK("children share new file data",source[1][j]==wanted(sequence,j)+119000&&newshared[j]==wanted(sequence,j)+119000&&newreadonly[j]==wanted(sequence,j)+119000);
  LOCKFORK_CHECK("child old private copy",source[2][j]==wanted(sequence,j)+(j==slot?123000:43000));
  LOCKFORK_CHECK("child new private copy",moved[3][j]==wanted(sequence,j)+(j==slot?121000:53000));
  LOCKFORK_CHECK("child retained new private",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000));
  LOCKFORK_CHECK("child moved old private",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
 }
 char byte='r';if(write(ready,&byte,1)!=1||close(ready)||read(release,&byte,1)!=1||byte!='g'||close(release))return 254;
 source[0][slot]=wanted(sequence,slot)+43000;source[1][slot]=wanted(sequence,slot)+53000;
 LOCKFORK_CHECK("child unlocks private page",munlock(moved[3],4096)==0);
 long after=locked_kb();LOCKFORK_CHECK("child lock accounting restored",after==0);
 LOCKFORK_CHECK("child compiled unmap",munmap(temporary,4096)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld,%ld\n",sequence,slot,getpid(),getppid(),getpgrp(),getuid(),checks,errors,before,during,after);
 int log=open("/output/lockfork-children.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 255;
 return errors?1:0;
}
static int fork_locked(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*oldreadonly,uint64_t*oldprivate,
                        uint64_t*newshared,uint64_t*newreadonly,uint64_t*newprivate,unsigned sequence,unsigned slot)
{
 (void)oldprivate;(void)newprivate;
 struct lockfork_window*all=lockfork_stages();if(all==MAP_FAILED)return 252;struct lockfork_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();LOCKFORK_CHECK("parent has two locked pages",before>=8);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 253;
 int ready[2],release[2];if(pipe(ready)||pipe(release))return 254;pid_t child=fork();if(child<0)return 255;
 if(!child){close(ready[0]);close(release[1]);_exit(child_locked(source,moved,oldshared,oldreadonly,newshared,newreadonly,w,sequence,slot,ready[1],release[0]));}
 close(ready[1]);close(release[0]);char byte=0;int received=read(ready[0],&byte,1);if(close(ready[0])||received!=1)return 252;
 LOCKFORK_CHECK("child handshake",byte=='r');LOCKFORK_CHECK("parent locks survive child unlock",locked_kb()==before);
 errno=0;int result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE),saved=errno;
 LOCKFORK_CHECK("parent shared remains locked",result==-1&&saved==EBUSY);
 errno=0;result=msync(moved[3],4096,MS_SYNC|MS_INVALIDATE);saved=errno;
 LOCKFORK_CHECK("parent private remains locked",result==-1&&saved==EBUSY);
 for(unsigned j=0;j<2;j++){
  LOCKFORK_CHECK("parent sees child old shared writes",source[0][j]==wanted(sequence,j)+117000&&moved[0][j]==wanted(sequence,j)+117000&&oldshared[j]==wanted(sequence,j)+117000&&oldreadonly[j]==wanted(sequence,j)+117000);
  LOCKFORK_CHECK("parent sees child new shared writes",source[1][j]==wanted(sequence,j)+119000&&moved[1][j]==wanted(sequence,j)+119000&&newshared[j]==wanted(sequence,j)+119000&&newreadonly[j]==wanted(sequence,j)+119000);
  LOCKFORK_CHECK("parent old private unchanged",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000));
  LOCKFORK_CHECK("parent new private unchanged",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
  LOCKFORK_CHECK("parent retained new private unchanged",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000));
  LOCKFORK_CHECK("parent moved old private unchanged",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 253;
 byte='g';if(write(release[1],&byte,1)!=1||close(release[1]))return 254;
 int status=-1;pid_t waited=waitpid(child,&status,0);LOCKFORK_CHECK("child drained",waited==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 255;
 for(unsigned j=0;j<2;j++){
  LOCKFORK_CHECK("old shared restored after child exit",source[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000);
  LOCKFORK_CHECK("new shared restored after child exit",source[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000);
 }
 long after=locked_kb();LOCKFORK_CHECK("parent lock accounting unchanged",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,before,after);
 int log=open("/output/lockfork-parents.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 252;
#ifdef RT_LOCKFORK_AFTER
 if(!errors){int executed=RT_LOCKFORK_AFTER(source,moved,oldshared,newshared,sequence,slot);if(executed)return executed;}
#endif
 if(munmap(all,4096))return 252;return errors?1:0;
}
#undef LOCKFORK_CHECK
static int audit_lockfork(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 253;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 254;struct lockfork_window*all=lockfork_stages();if(all==MAP_FAILED)return 255;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].written)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,4,%d\n",count,errors);
 if(munmap(all,4096))return 252;return errors?1:0;
}
#ifndef RT_LOCKFORK_MAIN
#define RT_LOCKFORK_MAIN __wrap_main
#endif
int RT_LOCKFORK_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--lockfork-audit")?audit_lockfork():retained_locked_main(argc,argv);}
