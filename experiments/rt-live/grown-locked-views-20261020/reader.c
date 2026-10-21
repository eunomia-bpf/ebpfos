// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int grow_locked(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_LOCKSPLIT_AFTER grow_locked
#define RT_LOCKSPLIT_MAIN retained_locksplit_main
#include "../split-locked-views-20261020/reader.c"
#undef RT_LOCKSPLIT_AFTER
#undef RT_LOCKSPLIT_MAIN
#include <sys/resource.h>
#include "state.h"
#define GROW_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"lockgrow seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int grow_locked(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot)
{
 int fd=open("/lockgrow-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct lockgrow_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED)return 1;struct lockgrow_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();GROW_CHECK("original locks",before==8);
 struct rlimit limit;if(getrlimit(RLIMIT_MEMLOCK,&limit))return 1;
 rlim_t inherited=limit.rlim_cur;if(limit.rlim_cur>65536){limit.rlim_cur=65536;if(setrlimit(RLIMIT_MEMLOCK,&limit))return 1;}
 GROW_CHECK("bounded lock allowance",limit.rlim_cur>=32768&&limit.rlim_cur<(1UL<<30));if(errors)return 1;
 size_t refused=(limit.rlim_cur+4095UL)&~4095UL;refused+=4096;
 off_t offset=4096+(off_t)sequence*12288;
 char*original=mmap(0,12288,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 char*private_original=mmap(0,12288,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 GROW_CHECK("reserve shared address and guard",original!=MAP_FAILED);GROW_CHECK("reserve private address and guard",private_original!=MAP_FAILED);if(errors)return 1;
 char*shared=mmap(original,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,fd,offset);
 char*copy=mmap(private_original,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_FIXED,fd,offset);
 GROW_CHECK("install shared first page",shared==original);GROW_CHECK("install private first page",copy==private_original);if(errors)return 1;
 ((uint64_t*)shared)[slot]=wanted(sequence,slot)+170000;
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 for(unsigned j=0;j<2;j++)GROW_CHECK("shared first page initialized",((uint64_t*)shared)[j]==wanted(sequence,j)+170000);
 ((uint64_t*)copy)[slot]=wanted(sequence,slot)+180000;
 atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 1;
 GROW_CHECK("lock shared first page",mlock(shared,4096)==0);GROW_CHECK("lock private first page",mlock(copy,4096)==0);GROW_CHECK("first page accounting",locked_kb()==before+8);
 errno=0;void*changed=mremap(shared,4096,refused,MREMAP_MAYMOVE);int saved=errno;
 GROW_CHECK("shared growth over lock limit",changed==MAP_FAILED&&saved==EAGAIN);if(changed!=MAP_FAILED)return 1;
 GROW_CHECK("refused shared growth preserves accounting",locked_kb()==before+8);
 errno=0;changed=mremap(copy,4096,refused,MREMAP_MAYMOVE);saved=errno;
 GROW_CHECK("private growth over lock limit",changed==MAP_FAILED&&saved==EAGAIN);if(changed!=MAP_FAILED)return 1;
 GROW_CHECK("refused private growth preserves accounting",locked_kb()==before+8);
 for(unsigned j=0;j<2;j++){
  GROW_CHECK("refusal preserves shared values",((uint64_t*)shared)[j]==wanted(sequence,j)+170000);
  GROW_CHECK("refusal preserves private values",((uint64_t*)copy)[j]==wanted(sequence,j)+(j==slot?180000:170000));
 }
 errno=0;int result=msync(shared,4096,MS_SYNC|MS_INVALIDATE);saved=errno;GROW_CHECK("refused shared growth preserves lock",result==-1&&saved==EBUSY);
 errno=0;result=msync(copy,4096,MS_SYNC|MS_INVALIDATE);saved=errno;GROW_CHECK("refused private growth preserves lock",result==-1&&saved==EBUSY);
 changed=mremap(shared,4096,12288,MREMAP_MAYMOVE);GROW_CHECK("grow guarded shared mapping",changed!=MAP_FAILED&&changed!=original);if(changed==MAP_FAILED)return 1;shared=changed;
 GROW_CHECK("shared growth charges two pages",locked_kb()==before+16);
 changed=mremap(copy,4096,12288,MREMAP_MAYMOVE);GROW_CHECK("grow guarded private mapping",changed!=MAP_FAILED&&changed!=private_original);if(changed==MAP_FAILED)return 1;copy=changed;
 GROW_CHECK("private growth charges two pages",locked_kb()==before+24);
 changed=mmap(original,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);GROW_CHECK("original shared address released",changed==original);if(changed!=original)return 1;
 changed=mmap(private_original,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);GROW_CHECK("original private address released",changed==private_original);if(changed!=private_original)return 1;
 GROW_CHECK("shared reservation remains unlocked",msync(original,12288,MS_SYNC|MS_INVALIDATE)==0);GROW_CHECK("private reservation remains unlocked",msync(private_original,12288,MS_SYNC|MS_INVALIDATE)==0);
 for(unsigned page=1;page<3;page++){
  uint64_t*s=(void*)(shared+page*4096),*p=(void*)(copy+page*4096);
  GROW_CHECK("new shared page initialized",s[0]==0&&s[1]==0);GROW_CHECK("new private page initialized",p[0]==0&&p[1]==0);p[slot]=wanted(sequence,slot)+190000+page;
 }
 atomic_fetch_or(&w->grown,1U<<slot);if(wait_bits(&w->grown,3))return 1;
 for(unsigned page=1;page<3;page++)((uint64_t*)(shared+page*4096))[slot]=wanted(sequence,slot)+200000+page;
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 1;
 for(unsigned j=0;j<2;j++){
  GROW_CHECK("growth retains shared first page",((uint64_t*)shared)[j]==wanted(sequence,j)+170000);
  GROW_CHECK("growth retains private first page",((uint64_t*)copy)[j]==wanted(sequence,j)+(j==slot?180000:170000));
  for(unsigned page=1;page<3;page++){
   GROW_CHECK("new shared pages cross groups",((uint64_t*)(shared+page*4096))[j]==wanted(sequence,j)+200000+page);
   GROW_CHECK("new private pages stay separate",((uint64_t*)(copy+page*4096))[j]==(j==slot?wanted(sequence,j)+190000+page:0));
  }
  GROW_CHECK("old component state unchanged",source[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000);
  GROW_CHECK("new component state unchanged",source[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000);
 }
 changed=mremap(shared,12288,4096,MREMAP_MAYMOVE);GROW_CHECK("shrink shared mapping",changed==shared);if(changed!=shared)return 1;GROW_CHECK("shared shrink releases two locks",locked_kb()==before+16);
 changed=mremap(copy,12288,4096,MREMAP_MAYMOVE);GROW_CHECK("shrink private mapping",changed==copy);if(changed!=copy)return 1;GROW_CHECK("private shrink releases two locks",locked_kb()==before+8);
 for(unsigned j=0;j<2;j++){
  GROW_CHECK("shared first page survives shrink",((uint64_t*)shared)[j]==wanted(sequence,j)+170000);
  GROW_CHECK("private first page survives shrink",((uint64_t*)copy)[j]==wanted(sequence,j)+(j==slot?180000:170000));
 }
 errno=0;result=msync(shared,4096,MS_SYNC|MS_INVALIDATE);saved=errno;GROW_CHECK("shared first page still locked",result==-1&&saved==EBUSY);
 errno=0;result=msync(copy,4096,MS_SYNC|MS_INVALIDATE);saved=errno;GROW_CHECK("private first page still locked",result==-1&&saved==EBUSY);
 GROW_CHECK("remove remaining shared lock",munmap(shared,4096)==0);GROW_CHECK("shared removal charges one page less",locked_kb()==before+4);
 GROW_CHECK("remove remaining private lock",munmap(copy,4096)==0);long after=locked_kb();GROW_CHECK("original lock accounting restored",after==before);
 GROW_CHECK("release original shared reservation",munmap(original,12288)==0);GROW_CHECK("release original private reservation",munmap(private_original,12288)==0);
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;GROW_CHECK("close temporary descriptor",close(fd)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%u,%ld,%ld,%llu,%llu\n",sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,before,after,(unsigned long long)limit.rlim_cur,(unsigned long long)inherited);
 int log=open("/output/lockgrow-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 1;
#ifdef RT_LOCKGROW_AFTER
 if(!errors){int lazy=RT_LOCKGROW_AFTER(source,moved,oldshared,newshared,sequence,slot);if(lazy)return lazy;}
#endif
 if(munmap(all,4096))return 1;return errors?1:0;
}
#undef GROW_CHECK
static int audit_lockgrow(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 1;int fd=open("/lockgrow-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct lockgrow_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].copied)!=expected;errors+=atomic_load(&all[i].grown)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_LOCKGROW_MAIN
#define RT_LOCKGROW_MAIN __wrap_main
#endif
int RT_LOCKGROW_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--lockgrow-audit")?audit_lockgrow():retained_locksplit_main(argc,argv);}
