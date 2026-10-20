// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int locked_views(uint64_t**,uint64_t**,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_FDCLOSED_AFTER_CHECKED locked_views
#define RT_FDCLOSED_MAIN retained_fdclosed_main
#include "../descriptor-free-views-20261020/reader.c"
#undef RT_FDCLOSED_AFTER_CHECKED
#undef RT_FDCLOSED_MAIN
#include "state.h"
static struct locked_window*locked_stages(void)
{
 int fd=open("/locked-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static long locked_kb(void)
{
 FILE*f=fopen("/proc/self/status","r");if(!f)return -1;char line[256];long value=-1;
 while(fgets(line,sizeof(line),f)){if(sscanf(line,"VmLck: %ld kB",&value)==1)break;}
 if(ferror(f)||fclose(f))return -1;return value;
}
#define LOCKED_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"locked seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int locked_views(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*oldreadonly,uint64_t*oldprivate,
                        uint64_t*newshared,uint64_t*newreadonly,uint64_t*newprivate,unsigned sequence,unsigned slot)
{
 struct locked_window*all=locked_stages();if(all==MAP_FAILED)return 238;struct locked_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();LOCKED_CHECK("initial locked accounting",before>=0);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 239;
 LOCKED_CHECK("lock old shared page",mlock(source[0],4096)==0);
 LOCKED_CHECK("lock new private page",mlock(moved[3],4096)==0);
 long during=locked_kb();LOCKED_CHECK("two pages accounted",during==before+8);
 atomic_fetch_or(&w->locked,1U<<slot);if(wait_bits(&w->locked,3))return 240;
 errno=0;int result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE),saved=errno;
 LOCKED_CHECK("locked shared invalidation refused",result==-1&&saved==EBUSY);
 errno=0;result=msync(moved[3],4096,MS_SYNC|MS_INVALIDATE);saved=errno;
 LOCKED_CHECK("locked private invalidation refused",result==-1&&saved==EBUSY);
 LOCKED_CHECK("locked shared synchronization",msync(source[0],4096,MS_SYNC)==0);
 LOCKED_CHECK("unlocked alias invalidation",msync(moved[0],4096,MS_SYNC|MS_INVALIDATE)==0);
 for(unsigned j=0;j<2;j++){
  LOCKED_CHECK("old shared aliases",source[0][j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000&&oldreadonly[j]==wanted(sequence,j)+43000);
  LOCKED_CHECK("new shared aliases",source[1][j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000&&newreadonly[j]==wanted(sequence,j)+53000);
  LOCKED_CHECK("retained old private",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000));
  LOCKED_CHECK("retained new private",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000));
  LOCKED_CHECK("moved old private",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  LOCKED_CHECK("locked moved new private",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
  LOCKED_CHECK("original old private",oldprivate[j]==wanted(sequence,j)+(j==slot?42000:41000));
  LOCKED_CHECK("original new private",newprivate[j]==wanted(sequence,j)+(j==slot?52000:51000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 241;
#ifdef RT_LOCKED_FORK
 if(!errors){int forked=RT_LOCKED_FORK(source,moved,oldshared,oldreadonly,oldprivate,newshared,newreadonly,newprivate,sequence,slot);if(forked)return forked;}
#endif
 LOCKED_CHECK("unlock shared page",munlock(source[0],4096)==0);
 LOCKED_CHECK("one page remains accounted",locked_kb()==before+4);
 LOCKED_CHECK("unlocked shared invalidation",msync(source[0],4096,MS_SYNC|MS_INVALIDATE)==0);
 errno=0;result=msync(moved[3],4096,MS_SYNC|MS_INVALIDATE);saved=errno;
 LOCKED_CHECK("private page remains locked",result==-1&&saved==EBUSY);
 atomic_fetch_or(&w->unlocked,1U<<slot);if(wait_bits(&w->unlocked,3))return 242;
 LOCKED_CHECK("unlock private page",munlock(moved[3],4096)==0);
 LOCKED_CHECK("unlocked private invalidation",msync(moved[3],4096,MS_SYNC|MS_INVALIDATE)==0);
 long after=locked_kb();LOCKED_CHECK("locked accounting restored",after==before);
 for(unsigned j=0;j<2;j++)LOCKED_CHECK("private copy survives unlocked invalidation",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 243;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%u,%ld,%ld,%ld\n",sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,before,during,after);
 int log=open("/output/locked-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 244;
 if(munmap(all,4096))return 245;return errors?246:0;
}
#undef LOCKED_CHECK
static int audit_locked(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 247;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 248;struct locked_window*all=locked_stages();if(all==MAP_FAILED)return 249;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].locked)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].unlocked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);
 if(munmap(all,4096))return 250;return errors?251:0;
}
#ifndef RT_LOCKED_MAIN
#define RT_LOCKED_MAIN __wrap_main
#endif
int RT_LOCKED_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--locked-audit")?audit_locked():retained_fdclosed_main(argc,argv);}
