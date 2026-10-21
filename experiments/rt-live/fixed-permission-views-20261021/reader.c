// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int fixed_permissions(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_LAZYFORK_AFTER fixed_permissions
#define RT_LAZYFORK_MAIN retained_lazyfork_main
#include "../lazy-locked-fork-views-20261020/reader.c"
#undef RT_LAZYFORK_AFTER
#undef RT_LAZYFORK_MAIN
#include "state.h"
#ifndef RT_FIXEDPERM_AFTER
#define RT_FIXEDPERM_AFTER(source,moved,oldshared,newshared,sequence,slot) 0
#endif
#define PERM_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"fixedperm seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int fixed_permissions(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot)
{
 int fd=open("/fixedperm-stages",O_RDWR|O_CLOEXEC),readonly=open("/fixedperm-stages",O_RDONLY|O_CLOEXEC);if(fd<0||readonly<0)return 1;
 struct fixedperm_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED)return 1;struct fixedperm_window*w=all+sequence;
 off_t offset=4096+(off_t)sequence*4096;
 uint64_t*shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,offset),*copy=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,offset);if(shared==MAP_FAILED||copy==MAP_FAILED)return 1;
 unsigned checks=0,errors=0;long before=locked_kb();PERM_CHECK("original accounting",before==8);
 shared[slot]=wanted(sequence,slot)+230000;
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 for(unsigned j=0;j<2;j++)PERM_CHECK("shared initial state",shared[j]==wanted(sequence,j)+230000);
 copy[slot]=wanted(sequence,slot)+231000;
 atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 1;
 PERM_CHECK("lock shared page",mlock(shared,4096)==0);PERM_CHECK("lock private page",mlock(copy,4096)==0);PERM_CHECK("two extra charges",locked_kb()==before+8);
 errno=0;void*result=mmap(shared,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,readonly,offset);int saved=errno;
 PERM_CHECK("shared writable replacement refused",result==MAP_FAILED&&saved==EACCES);PERM_CHECK("refused shared replacement keeps charges",locked_kb()==before+8);
 errno=0;result=mmap(copy,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,readonly,offset);saved=errno;
 PERM_CHECK("private to shared writable replacement refused",result==MAP_FAILED&&saved==EACCES);PERM_CHECK("refused private replacement keeps charges",locked_kb()==before+8);
 errno=0;result=mmap(shared,4096,PROT_READ,MAP_SHARED_VALIDATE|MAP_FIXED|MAP_SYNC,fd,offset);saved=errno;
 PERM_CHECK("strict synchronous mapping refused",result==MAP_FAILED&&saved==EOPNOTSUPP);PERM_CHECK("refused strict replacement keeps charges",locked_kb()==before+8);
 for(unsigned j=0;j<2;j++){
  PERM_CHECK("refusals preserve shared contents",shared[j]==wanted(sequence,j)+230000);
  PERM_CHECK("refusals preserve private contents",copy[j]==wanted(sequence,j)+(j==slot?231000:230000));
 }
 errno=0;int rc=msync(shared,4096,MS_SYNC|MS_INVALIDATE);saved=errno;PERM_CHECK("refusals preserve shared lock",rc==-1&&saved==EBUSY);
 errno=0;rc=msync(copy,4096,MS_SYNC|MS_INVALIDATE);saved=errno;PERM_CHECK("refusals preserve private lock",rc==-1&&saved==EBUSY);
 atomic_fetch_or(&w->failed,1U<<slot);if(wait_bits(&w->failed,3))return 1;
 shared[slot]=wanted(sequence,slot)+245000;
 atomic_fetch_or(&w->shared_written,1U<<slot);if(wait_bits(&w->shared_written,3))return 1;
 for(unsigned j=0;j<2;j++){
  PERM_CHECK("shared remains writable across groups",shared[j]==wanted(sequence,j)+245000);
  PERM_CHECK("private copies survive shared changes",copy[j]==wanted(sequence,j)+(j==slot?231000:230000));
 }
 result=mmap(copy,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_FIXED,readonly,offset);
 PERM_CHECK("private replacement from read-only descriptor allowed",result==copy);if(result!=copy)return 1;
 PERM_CHECK("successful replacement drops old private lock",locked_kb()==before+4);
 for(unsigned j=0;j<2;j++)PERM_CHECK("replacement discards private contents",copy[j]==wanted(sequence,j)+245000);
 copy[slot]=wanted(sequence,slot)+247000;
 atomic_fetch_or(&w->replaced,1U<<slot);if(wait_bits(&w->replaced,3))return 1;
 PERM_CHECK("new private mapping is not locked",msync(copy,4096,MS_SYNC|MS_INVALIDATE)==0);
 uint64_t*legacy=mmap(0,4096,PROT_READ,MAP_SHARED|MAP_SYNC,readonly,offset),*strict=mmap(0,4096,PROT_READ,MAP_SHARED_VALIDATE,readonly,offset);
 PERM_CHECK("legacy shared ignores unsupported synchronous flag",legacy!=MAP_FAILED);PERM_CHECK("strict shared without synchronous flag allowed",strict!=MAP_FAILED);if(legacy==MAP_FAILED||strict==MAP_FAILED)return 1;
 for(unsigned j=0;j<2;j++){
  PERM_CHECK("aliases observe shared contents",legacy[j]==wanted(sequence,j)+245000&&strict[j]==legacy[j]&&shared[j]==legacy[j]);
  PERM_CHECK("replacement private copies independent",copy[j]==wanted(sequence,j)+(j==slot?247000:245000));
  PERM_CHECK("old component state preserved",source[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000);
  PERM_CHECK("new component state preserved",source[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000);
 }
 PERM_CHECK("release legacy alias",munmap(legacy,4096)==0);PERM_CHECK("release strict alias",munmap(strict,4096)==0);
 PERM_CHECK("release locked shared mapping",munmap(shared,4096)==0);PERM_CHECK("original charges after shared removal",locked_kb()==before);
 PERM_CHECK("release unlocked replacement",munmap(copy,4096)==0);long after=locked_kb();PERM_CHECK("original accounting restored",after==before);
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;
 PERM_CHECK("close writable descriptor",close(fd)==0);PERM_CHECK("close read-only descriptor",close(readonly)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,before,after);
 if(lazy_log("/output/fixedperm-participants.csv",row,n,sizeof(row))||munmap(all,4096))return 1;return errors?1:RT_FIXEDPERM_AFTER(source,moved,oldshared,newshared,sequence,slot);
}
#undef PERM_CHECK
static int fixedperm_init(void)
{return lazy_init_file("/fixedperm-stages",1048576,0,0660)||lazy_init_file("/output/fixedperm-participants.csv",0,"sequence,slot,pid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int audit_fixedperm(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;
 int fd=open("/fixedperm-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct fixedperm_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].copied)!=expected;errors+=atomic_load(&all[i].failed)!=expected;errors+=atomic_load(&all[i].shared_written)!=expected;errors+=atomic_load(&all[i].replaced)!=expected;errors+=atomic_load(&all[i].restored)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,6,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_FIXEDPERM_MAIN
#define RT_FIXEDPERM_MAIN __wrap_main
#endif
int RT_FIXEDPERM_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--fixedperm-init"))return fixedperm_init();if(argc==2&&!strcmp(argv[1],"--fixedperm-audit"))return audit_fixedperm();return retained_lazyfork_main(argc,argv);}
