// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int split_locked(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_LOCKMOVE_AFTER split_locked
#define RT_LOCKMOVE_MAIN retained_lockmove_main
#include "../moved-locked-views-20261020/reader.c"
#undef RT_LOCKMOVE_AFTER
#undef RT_LOCKMOVE_MAIN
#include "state.h"
#define SPLIT_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"locksplit seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int split_locked(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot)
{
 int fd=open("/locksplit-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct locksplit_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED)return 1;struct locksplit_window*w=all+sequence;
 off_t offset=4096+(off_t)sequence*12288;
 char*shared=mmap(0,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,offset);
 char*copy=mmap(0,12288,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,offset);
 if(shared==MAP_FAILED||copy==MAP_FAILED)return 1;
 unsigned checks=0,errors=0;long before=locked_kb();SPLIT_CHECK("original locks",before==8);
 for(unsigned page=0;page<3;page++){((uint64_t*)(shared+page*4096))[slot]=wanted(sequence,slot)+140000+page;}
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 for(unsigned page=0;page<3;page++){
  uint64_t*s=(void*)(shared+page*4096),*p=(void*)(copy+page*4096);
  SPLIT_CHECK("initial shared values",s[0]==wanted(sequence,0)+140000+page&&s[1]==wanted(sequence,1)+140000+page);
  p[slot]=wanted(sequence,slot)+150000+page;
 }
 atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 1;
 SPLIT_CHECK("lock shared extent",mlock(shared,12288)==0);SPLIT_CHECK("lock private extent",mlock(copy,12288)==0);
 SPLIT_CHECK("six new locks",locked_kb()==before+24);
 SPLIT_CHECK("unlock shared middle",munlock(shared+4096,4096)==0);SPLIT_CHECK("unlock private middle",munlock(copy+4096,4096)==0);
 SPLIT_CHECK("four retained locks",locked_kb()==before+16);
 SPLIT_CHECK("protect unlocked shared middle",mprotect(shared+4096,4096,PROT_NONE)==0);
 SPLIT_CHECK("restore shared middle permission",mprotect(shared+4096,4096,PROT_READ|PROT_WRITE)==0);
 SPLIT_CHECK("protect unlocked private middle",mprotect(copy+4096,4096,PROT_NONE)==0);
 SPLIT_CHECK("restore private middle permission",mprotect(copy+4096,4096,PROT_READ|PROT_WRITE)==0);
 SPLIT_CHECK("permissions preserve accounting",locked_kb()==before+16);
 for(unsigned page=0;page<3;page++){
  errno=0;int result=msync(shared+page*4096,4096,MS_SYNC|MS_INVALIDATE),saved=errno;
  SPLIT_CHECK("shared lock boundaries",page==1?result==0:result==-1&&saved==EBUSY);
  errno=0;result=msync(copy+page*4096,4096,MS_SYNC|MS_INVALIDATE);saved=errno;
  SPLIT_CHECK("private lock boundaries",page==1?result==0:result==-1&&saved==EBUSY);
  ((uint64_t*)(shared+page*4096))[slot]=wanted(sequence,slot)+160000+page;
 }
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 1;
 for(unsigned page=0;page<3;page++)for(unsigned j=0;j<2;j++){
  SPLIT_CHECK("shared writes cross groups",((uint64_t*)(shared+page*4096))[j]==wanted(sequence,j)+160000+page);
  SPLIT_CHECK("private copies survive split",((uint64_t*)(copy+page*4096))[j]==wanted(sequence,j)+(j==slot?150000:140000)+page);
 }
 SPLIT_CHECK("relock shared middle",mlock(shared+4096,4096)==0);SPLIT_CHECK("relock private middle",mlock(copy+4096,4096)==0);
 SPLIT_CHECK("rejoined lock accounting",locked_kb()==before+24);
 SPLIT_CHECK("remove locked shared middle",munmap(shared+4096,4096)==0);SPLIT_CHECK("shared removal drops one lock",locked_kb()==before+20);
 SPLIT_CHECK("remove locked private middle",munmap(copy+4096,4096)==0);SPLIT_CHECK("private removal drops one lock",locked_kb()==before+16);
 void*restored=mmap(shared+4096,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED_NOREPLACE,fd,offset+4096);
 SPLIT_CHECK("restore shared hole",restored==shared+4096);if(restored!=shared+4096)return 1;
 restored=mmap(copy+4096,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_FIXED_NOREPLACE,fd,offset+4096);
 SPLIT_CHECK("restore private hole",restored==copy+4096);if(restored!=copy+4096)return 1;
 SPLIT_CHECK("restored middle remains unlocked",locked_kb()==before+16);
 SPLIT_CHECK("shared middle invalidation succeeds",msync(shared+4096,4096,MS_SYNC|MS_INVALIDATE)==0);
 SPLIT_CHECK("private middle invalidation succeeds",msync(copy+4096,4096,MS_SYNC|MS_INVALIDATE)==0);
 for(unsigned j=0;j<2;j++){
  SPLIT_CHECK("shared middle retains backing",((uint64_t*)(shared+4096))[j]==wanted(sequence,j)+160001);
  SPLIT_CHECK("new private middle reads backing",((uint64_t*)(copy+4096))[j]==wanted(sequence,j)+160001);
  for(unsigned page=0;page<3;page+=2)SPLIT_CHECK("outer private pages retain copies",((uint64_t*)(copy+page*4096))[j]==wanted(sequence,j)+(j==slot?150000:140000)+page);
  SPLIT_CHECK("old component shared state unchanged",source[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000);
  SPLIT_CHECK("new component shared state unchanged",source[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000);
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 1;
 SPLIT_CHECK("unlock surviving shared pages",munlock(shared,12288)==0);SPLIT_CHECK("unlock surviving private pages",munlock(copy,12288)==0);
 long after=locked_kb();SPLIT_CHECK("original lock accounting restored",after==before);
 for(unsigned page=0;page<3;page++){
  SPLIT_CHECK("shared extent unlocked",msync(shared+page*4096,4096,MS_SYNC|MS_INVALIDATE)==0);
  SPLIT_CHECK("private extent unlocked",msync(copy+page*4096,4096,MS_SYNC|MS_INVALIDATE)==0);
 }
 SPLIT_CHECK("release shared extent",munmap(shared,12288)==0);SPLIT_CHECK("release private extent",munmap(copy,12288)==0);
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;
 SPLIT_CHECK("close temporary descriptor",close(fd)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,before,after);
 int log=open("/output/locksplit-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 1;
#ifdef RT_LOCKSPLIT_AFTER
 if(!errors){int grow=RT_LOCKSPLIT_AFTER(source,moved,oldshared,newshared,sequence,slot);if(grow)return grow;}
#endif
 if(munmap(all,4096))return 1;return errors?1:0;
}
#undef SPLIT_CHECK
static int audit_locksplit(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 1;int fd=open("/locksplit-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct locksplit_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].copied)!=expected;errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_LOCKSPLIT_MAIN
#define RT_LOCKSPLIT_MAIN __wrap_main
#endif
int RT_LOCKSPLIT_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--locksplit-audit")?audit_locksplit():retained_lockmove_main(argc,argv);}
