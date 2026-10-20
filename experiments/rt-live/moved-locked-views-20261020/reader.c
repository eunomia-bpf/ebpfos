// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int move_locked(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_LOCKEXEC_AFTER move_locked
#define RT_LOCKEXEC_MAIN retained_lockexec_main
#include "../exec-locked-views-20261020/reader.c"
#undef RT_LOCKEXEC_AFTER
#undef RT_LOCKEXEC_MAIN
#include "state.h"
static struct lockmove_window*lockmove_stages(void)
{
 int fd=open("/lockmove-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
#define LOCKMOVE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"lockmove seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int move_locked(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot)
{
 struct lockmove_window*all=lockmove_stages();if(all==MAP_FAILED)return 1;struct lockmove_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();LOCKMOVE_CHECK("two original locks",before==8);
 char*target=mmap(0,8192,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);LOCKMOVE_CHECK("reserve destinations",target!=MAP_FAILED);if(target==MAP_FAILED)return 1;
 uint64_t*old=(void*)target,*copy=(void*)(target+4096);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 void*changed=mremap(source[0],4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED,old);LOCKMOVE_CHECK("move locked shared mapping",changed==old);if(changed!=old)return 1;
 changed=mremap(moved[3],4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED,copy);LOCKMOVE_CHECK("move locked private mapping",changed==copy);if(changed!=copy)return 1;
 changed=mmap(source[0],4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);LOCKMOVE_CHECK("old shared address released",changed==source[0]);if(changed!=source[0])return 1;
 changed=mmap(moved[3],4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);LOCKMOVE_CHECK("old private address released",changed==moved[3]);if(changed!=moved[3])return 1;
 LOCKMOVE_CHECK("move preserves lock accounting",locked_kb()==before);
 errno=0;int result=msync(old,4096,MS_SYNC|MS_INVALIDATE),saved=errno;LOCKMOVE_CHECK("shared lock follows move",result==-1&&saved==EBUSY);
 errno=0;result=msync(copy,4096,MS_SYNC|MS_INVALIDATE);saved=errno;LOCKMOVE_CHECK("private lock follows move",result==-1&&saved==EBUSY);
 LOCKMOVE_CHECK("old shared placeholder unlocked",msync(source[0],4096,MS_SYNC|MS_INVALIDATE)==0);
 LOCKMOVE_CHECK("old private placeholder unlocked",msync(moved[3],4096,MS_SYNC|MS_INVALIDATE)==0);
 old[slot]=wanted(sequence,slot)+131000;copy[slot]=wanted(sequence,slot)+133000;
 atomic_fetch_or(&w->moved,1U<<slot);if(wait_bits(&w->moved,3))return 1;
 for(unsigned j=0;j<2;j++){
  LOCKMOVE_CHECK("shared aliases follow moved writes",old[j]==wanted(sequence,j)+131000&&oldshared[j]==wanted(sequence,j)+131000&&moved[0][j]==wanted(sequence,j)+131000);
  LOCKMOVE_CHECK("moved private copy independent",copy[j]==wanted(sequence,j)+(j==slot?133000:53000));
  LOCKMOVE_CHECK("retained old private unchanged",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000));
  LOCKMOVE_CHECK("retained new private unchanged",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000));
  LOCKMOVE_CHECK("new shared aliases unchanged",source[1][j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000);
  LOCKMOVE_CHECK("other moved old private unchanged",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 1;
 old[slot]=wanted(sequence,slot)+43000;copy[slot]=wanted(sequence,slot)+93000;
 changed=mremap(old,4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED,source[0]);LOCKMOVE_CHECK("restore shared address",changed==source[0]);if(changed!=source[0])return 1;
 changed=mremap(copy,4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED,moved[3]);LOCKMOVE_CHECK("restore private address",changed==moved[3]);if(changed!=moved[3])return 1;
 changed=mmap(target,8192,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);LOCKMOVE_CHECK("destinations released after restore",changed==target);if(changed!=target)return 1;
 long after=locked_kb();LOCKMOVE_CHECK("restored lock accounting",after==before);
 errno=0;result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE);saved=errno;LOCKMOVE_CHECK("restored shared lock",result==-1&&saved==EBUSY);
 errno=0;result=msync(moved[3],4096,MS_SYNC|MS_INVALIDATE);saved=errno;LOCKMOVE_CHECK("restored private lock",result==-1&&saved==EBUSY);
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;
 for(unsigned j=0;j<2;j++){
  LOCKMOVE_CHECK("shared data restored",source[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000);
  LOCKMOVE_CHECK("private data restored",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 LOCKMOVE_CHECK("release destination reservation",munmap(target,8192)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,before,after);
 int log=open("/output/lockmove-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 1;
#ifdef RT_LOCKMOVE_AFTER
 if(!errors){int split=RT_LOCKMOVE_AFTER(source,moved,oldshared,newshared,sequence,slot);if(split)return split;}
#endif
 if(munmap(all,4096))return 1;return errors?1:0;
}
#undef LOCKMOVE_CHECK
static int audit_lockmove(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 1;struct lockmove_window*all=lockmove_stages();if(all==MAP_FAILED)return 1;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].moved)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,4,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_LOCKMOVE_MAIN
#define RT_LOCKMOVE_MAIN __wrap_main
#endif
int RT_LOCKMOVE_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--lockmove-audit")?audit_lockmove():retained_lockexec_main(argc,argv);}
