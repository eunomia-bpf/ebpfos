// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int clone_mappings(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_FIXEDPERM_AFTER clone_mappings
#define RT_FIXEDPERM_MAIN retained_fixedperm_main
#include "../fixed-permission-views-20261021/reader.c"
#undef RT_FIXEDPERM_AFTER
#undef RT_FIXEDPERM_MAIN
#include "state.h"
#ifndef RT_CLONE_AFTER
#define RT_CLONE_AFTER(source,moved,oldshared,newshared,sequence,slot) 0
#endif
#define CLONE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"clone seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int clone_mappings(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot)
{
 int fd=open("/clone-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct clone_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;struct clone_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();CLONE_CHECK("original charges",before==8);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 uint64_t*oldclone=mremap(source[0],0,4096,MREMAP_MAYMOVE);
 CLONE_CHECK("clone locked shared mapping",oldclone!=MAP_FAILED&&oldclone!=source[0]);if(oldclone==MAP_FAILED)return 1;
 CLONE_CHECK("cloned shared lock separately charged",locked_kb()==before+4);
 uint64_t*target=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CLONE_CHECK("reserve fixed destination",target!=MAP_FAILED);if(target==MAP_FAILED)return 1;target[0]=wanted(sequence,slot);
 uint64_t*newclone=mremap(source[1],0,4096,MREMAP_FIXED|MREMAP_MAYMOVE,target);
 CLONE_CHECK("clone shared mapping over destination",newclone==target);if(newclone!=target)return 1;
 CLONE_CHECK("unlocked clone adds no charge",locked_kb()==before+4);
 uint64_t*guard=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CLONE_CHECK("reserve refusal destination",guard!=MAP_FAILED);if(guard==MAP_FAILED)return 1;guard[0]=wanted(sequence,slot)+250000;
 CLONE_CHECK("lock refusal destination",mlock(guard,4096)==0);CLONE_CHECK("guard lock charged",locked_kb()==before+8);
 errno=0;void*result=mremap(moved[3],0,4096,MREMAP_FIXED|MREMAP_MAYMOVE,guard);int saved=errno;
 CLONE_CHECK("private clone refused",result==MAP_FAILED&&saved==EINVAL);CLONE_CHECK("refused fixed clone preserves destination",guard[0]==wanted(sequence,slot)+250000);CLONE_CHECK("refused clone preserves charges",locked_kb()==before+8);
 errno=0;int rc=msync(guard,4096,MS_SYNC|MS_INVALIDATE);saved=errno;CLONE_CHECK("refusal preserves destination lock",rc==-1&&saved==EBUSY);
 errno=0;result=mremap((char*)source[0]+8,0,4096,MREMAP_MAYMOVE);saved=errno;CLONE_CHECK("unaligned clone refused",result==MAP_FAILED&&saved==EINVAL);CLONE_CHECK("unaligned refusal preserves charges",locked_kb()==before+8);
 CLONE_CHECK("release refusal destination",munmap(guard,4096)==0);CLONE_CHECK("guard charge removed",locked_kb()==before+4);
 for(unsigned j=0;j<2;j++){
  CLONE_CHECK("old clone initialized from live state",oldclone[j]==wanted(sequence,j)+43000);
  CLONE_CHECK("new clone replaces destination contents",newclone[j]==wanted(sequence,j)+53000);
 }
 errno=0;rc=msync(oldclone,4096,MS_SYNC|MS_INVALIDATE);saved=errno;CLONE_CHECK("old clone inherits locked flag",rc==-1&&saved==EBUSY);
 CLONE_CHECK("new clone remains unlocked",msync(newclone,4096,MS_SYNC|MS_INVALIDATE)==0);
 atomic_fetch_or(&w->cloned,1U<<slot);if(wait_bits(&w->cloned,3))return 1;
 oldclone[slot]=wanted(sequence,slot)+260000;newclone[slot]=wanted(sequence,slot)+270000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 1;
 for(unsigned j=0;j<2;j++){
  CLONE_CHECK("old clone shares writes across groups",oldclone[j]==wanted(sequence,j)+260000&&source[0][j]==oldclone[j]&&moved[0][j]==oldclone[j]&&oldshared[j]==oldclone[j]);
  CLONE_CHECK("new clone shares writes across groups",newclone[j]==wanted(sequence,j)+270000&&source[1][j]==newclone[j]&&moved[1][j]==newclone[j]&&newshared[j]==newclone[j]);
  CLONE_CHECK("old source private copy preserved",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000));
  CLONE_CHECK("old moved private copy preserved",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  CLONE_CHECK("new source private copy preserved",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000));
  CLONE_CHECK("new moved private copy preserved",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 1;
 source[0][slot]=wanted(sequence,slot)+43000;source[1][slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;
 for(unsigned j=0;j<2;j++){
  CLONE_CHECK("old original and clone restored",oldclone[j]==wanted(sequence,j)+43000&&source[0][j]==oldclone[j]&&oldshared[j]==oldclone[j]);
  CLONE_CHECK("new original and clone restored",newclone[j]==wanted(sequence,j)+53000&&source[1][j]==newclone[j]&&newshared[j]==newclone[j]);
 }
 CLONE_CHECK("unlock only cloned mapping",munlock(oldclone,4096)==0);CLONE_CHECK("original charges survive clone unlock",locked_kb()==before);CLONE_CHECK("unlocked clone invalidation succeeds",msync(oldclone,4096,MS_SYNC|MS_INVALIDATE)==0);
 errno=0;rc=msync(source[0],4096,MS_SYNC|MS_INVALIDATE);saved=errno;CLONE_CHECK("original mapping remains locked",rc==-1&&saved==EBUSY);
 CLONE_CHECK("release old shared clone",munmap(oldclone,4096)==0);CLONE_CHECK("release new shared clone",munmap(newclone,4096)==0);
 long after=locked_kb();CLONE_CHECK("original accounting restored",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,before,after);
 if(lazy_log("/output/clone-participants.csv",row,n,sizeof(row))||munmap(all,4096))return 1;return errors?1:RT_CLONE_AFTER(source,moved,oldshared,newshared,sequence,slot);
}
#undef CLONE_CHECK
static int clone_init(void)
{return lazy_init_file("/clone-stages",4096,0,0660)||lazy_init_file("/output/clone-participants.csv",0,"sequence,slot,pid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int audit_clone(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;
 int fd=open("/clone-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct clone_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].cloned)!=expected;errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_CLONE_MAIN
#define RT_CLONE_MAIN __wrap_main
#endif
int RT_CLONE_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--clone-init"))return clone_init();if(argc==2&&!strcmp(argv[1],"--clone-audit"))return audit_clone();return retained_fixedperm_main(argc,argv);}
