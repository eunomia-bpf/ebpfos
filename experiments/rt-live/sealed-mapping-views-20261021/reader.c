// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int seal_mappings(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_CLONE_AFTER seal_mappings
#define RT_CLONE_MAIN retained_clone_main
#include "../cloned-mapping-views-20261021/reader.c"
#undef RT_CLONE_AFTER
#undef RT_CLONE_MAIN
#include "state.h"
#ifndef RT_SEALMAP_AFTER
#define RT_SEALMAP_AFTER(source,moved,oldshared,newshared,sequence,slot,aliases) 0
#endif
#ifndef SYS_mseal
#define SYS_mseal 462 /* frozen x86-64 syscall table */
#endif
#define SEAL_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"sealmap seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int seal_mappings(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot)
{
 int fd=open("/sealmap-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct sealmap_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;struct sealmap_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();SEAL_CHECK("original accounting",before==8);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 uint64_t*alias[2];alias[0]=mremap(source[0],0,4096,MREMAP_MAYMOVE);SEAL_CHECK("clone old shared view",alias[0]!=MAP_FAILED);if(alias[0]==MAP_FAILED)return 1;
 SEAL_CHECK("clone lock charged",locked_kb()==before+4);SEAL_CHECK("unlock clone",munlock(alias[0],4096)==0);
 alias[1]=mremap(source[1],0,4096,MREMAP_MAYMOVE);SEAL_CHECK("clone new shared view",alias[1]!=MAP_FAILED);if(alias[1]==MAP_FAILED)return 1;
 SEAL_CHECK("clones preserve original accounting",locked_kb()==before);
 errno=0;long rc=syscall(SYS_mseal,alias[0],4096,1);int saved=errno;SEAL_CHECK("unknown seal flag refused",rc==-1&&saved==EINVAL);
 errno=0;rc=syscall(SYS_mseal,(char*)alias[1]+8,4096,0);saved=errno;SEAL_CHECK("unaligned seal refused",rc==-1&&saved==EINVAL);
 for(unsigned i=0;i<2;i++){SEAL_CHECK("failed seal allows protection downgrade",mprotect(alias[i],4096,PROT_READ)==0);SEAL_CHECK("failed seal allows protection restore",mprotect(alias[i],4096,PROT_READ|PROT_WRITE)==0);}
 char*guard=mmap(0,12288,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);SEAL_CHECK("reserve refusal extent",guard!=MAP_FAILED);if(guard==MAP_FAILED)return 1;
 ((uint64_t*)guard)[0]=wanted(sequence,slot)+280000;((uint64_t*)(guard+8192))[0]=wanted(sequence,slot)+281000;
 SEAL_CHECK("make gap in refusal extent",munmap(guard+4096,4096)==0);
 errno=0;rc=syscall(SYS_mseal,guard,12288,0);saved=errno;SEAL_CHECK("seal across gap refused",rc==-1&&saved==ENOMEM);
 for(unsigned i=0;i<2;i++){char*p=guard+8192*i;SEAL_CHECK("gap refusal leaves extent unsealed",mprotect(p,4096,PROT_READ)==0);SEAL_CHECK("gap refusal allows protection restore",mprotect(p,4096,PROT_READ|PROT_WRITE)==0);}
 SEAL_CHECK("lock refusal destination",mlock(guard,4096)==0);SEAL_CHECK("guard lock charged",locked_kb()==before+4);
 for(unsigned i=0;i<2;i++)SEAL_CHECK("seal shared alias",syscall(SYS_mseal,alias[i],4096,0)==0);
 SEAL_CHECK("repeat seal succeeds",syscall(SYS_mseal,alias[0],4096,0)==0);
 for(unsigned i=0;i<2;i++){
  errno=0;rc=mprotect(alias[i],4096,PROT_READ);saved=errno;SEAL_CHECK("sealed protection change refused",rc==-1&&saved==EPERM);
  errno=0;rc=munmap(alias[i],4096);saved=errno;SEAL_CHECK("sealed removal refused",rc==-1&&saved==EPERM);
  errno=0;void*p=mmap(alias[i],4096,PROT_READ|PROT_WRITE,MAP_FIXED|MAP_PRIVATE|MAP_ANONYMOUS,-1,0);saved=errno;SEAL_CHECK("sealed fixed replacement refused",p==MAP_FAILED&&saved==EPERM);
  errno=0;p=mremap(alias[i],4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED,guard);saved=errno;SEAL_CHECK("moving sealed source refused",p==MAP_FAILED&&saved==EPERM);
  errno=0;p=mremap(guard,4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED,alias[i]);saved=errno;SEAL_CHECK("moving over sealed destination refused",p==MAP_FAILED&&saved==EPERM);
  SEAL_CHECK("refusals preserve guard contents",((uint64_t*)guard)[0]==wanted(sequence,slot)+280000&&((uint64_t*)(guard+8192))[0]==wanted(sequence,slot)+281000);
  SEAL_CHECK("refusals preserve guard lock charge",locked_kb()==before+4);
  SEAL_CHECK("sealing leaves alias unlocked",msync(alias[i],4096,MS_SYNC|MS_INVALIDATE)==0);
  for(unsigned j=0;j<2;j++)SEAL_CHECK("sealed alias contents preserved",alias[i][j]==wanted(sequence,j)+(i?53000:43000));
 }
 atomic_fetch_or(&w->sealed,1U<<slot);if(wait_bits(&w->sealed,3))return 1;
 alias[0][slot]=wanted(sequence,slot)+290000;alias[1][slot]=wanted(sequence,slot)+300000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 1;
 for(unsigned j=0;j<2;j++){
  SEAL_CHECK("sealed old alias remains writable and shared",alias[0][j]==wanted(sequence,j)+290000&&source[0][j]==alias[0][j]&&moved[0][j]==alias[0][j]&&oldshared[j]==alias[0][j]);
  SEAL_CHECK("sealed new alias remains writable and shared",alias[1][j]==wanted(sequence,j)+300000&&source[1][j]==alias[1][j]&&moved[1][j]==alias[1][j]&&newshared[j]==alias[1][j]);
  SEAL_CHECK("old private copies preserved",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000)&&moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  SEAL_CHECK("new private copies preserved",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000)&&moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 1;
 source[0][slot]=wanted(sequence,slot)+43000;source[1][slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;
 for(unsigned j=0;j<2;j++){SEAL_CHECK("old sealed alias restored",alias[0][j]==wanted(sequence,j)+43000&&oldshared[j]==alias[0][j]);SEAL_CHECK("new sealed alias restored",alias[1][j]==wanted(sequence,j)+53000&&newshared[j]==alias[1][j]);}
 errno=0;rc=msync(source[0],4096,MS_SYNC|MS_INVALIDATE);saved=errno;SEAL_CHECK("original mapping remains locked",rc==-1&&saved==EBUSY);
 SEAL_CHECK("release guard prefix",munmap(guard,4096)==0);SEAL_CHECK("release guard suffix",munmap(guard+8192,4096)==0);long after=locked_kb();SEAL_CHECK("original accounting restored",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,before,after);
 if(lazy_log("/output/sealmap-participants.csv",row,n,sizeof(row))||munmap(all,4096))return 1;return errors?1:RT_SEALMAP_AFTER(source,moved,oldshared,newshared,sequence,slot,alias); /* Sealed aliases remain until reader exit. */
}
#undef SEAL_CHECK
static int sealmap_init(void)
{return lazy_init_file("/sealmap-stages",4096,0,0660)||lazy_init_file("/output/sealmap-participants.csv",0,"sequence,slot,pid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int audit_sealmap(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;
 int fd=open("/sealmap-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct sealmap_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].sealed)!=expected;errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_SEALMAP_MAIN
#define RT_SEALMAP_MAIN __wrap_main
#endif
int RT_SEALMAP_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--sealmap-init"))return sealmap_init();if(argc==2&&!strcmp(argv[1],"--sealmap-audit"))return audit_sealmap();return retained_clone_main(argc,argv);}
