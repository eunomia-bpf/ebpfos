// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int retained_views(int,int,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_PROTECTION_NEXT retained_views
#define RT_PROTECTION_MAIN retained_protection_main
#include "../protection-failure-views-20261020/reader.c"
#undef RT_PROTECTION_NEXT
#undef RT_PROTECTION_MAIN
#include "state.h"
static struct retained_window*retained_stages(void)
{
 int fd=open("/retained-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
#define RETAINED_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"retained seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int retained_views(int oldfd,int newfd,uint64_t*oldshared,uint64_t*oldreadonly,uint64_t*oldprivate,
                          uint64_t*newshared,uint64_t*newreadonly,uint64_t*newprivate,unsigned sequence,unsigned slot)
{
 struct retained_window*all=retained_stages();if(all==MAP_FAILED)return 201;struct retained_window*w=all+sequence;
 unsigned checks=0,errors=0;struct stat oldst={0},newst={0};
 RETAINED_CHECK("old descriptor",fstat(oldfd,&oldst)==0&&oldst.st_size==4096);
 RETAINED_CHECK("new descriptor",fstat(newfd,&newst)==0&&newst.st_size==4096);
 RETAINED_CHECK("separate files",oldst.st_dev==newst.st_dev&&oldst.st_ino!=newst.st_ino);
 char*target=mmap(0,16384,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(target==MAP_FAILED)return 202;
 uint64_t*source[4],*moved[4];
 for(unsigned i=0;i<4;i++){
  source[i]=mmap(0,4096,PROT_READ|PROT_WRITE,i<2?MAP_SHARED:MAP_PRIVATE,i%2?newfd:oldfd,0);
  if(source[i]==MAP_FAILED)return 203;
  for(unsigned j=0;j<2;j++)RETAINED_CHECK("initial file bytes",source[i][j]==wanted(sequence,j)+(i%2?53000:43000));
 }
 source[2][slot]=wanted(sequence,slot)+91000;source[3][slot]=wanted(sequence,slot)+93000;
 atomic_fetch_or(&w->mapped,1U<<slot);if(wait_bits(&w->mapped,3))return 204;
 for(unsigned i=0;i<4;i++){
  moved[i]=(void*)(target+4096*i);
  void*p=mremap(source[i],4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED|MREMAP_DONTUNMAP,moved[i]);
  RETAINED_CHECK("move with source retained",p==(void*)moved[i]);if(p!=(void*)moved[i])return 205;
 }
 for(unsigned j=0;j<2;j++){
  RETAINED_CHECK("retained old shared",source[0][j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000);
  RETAINED_CHECK("retained new shared",source[1][j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000);
  RETAINED_CHECK("old source refaults file",source[2][j]==wanted(sequence,j)+43000);
  RETAINED_CHECK("new source refaults file",source[3][j]==wanted(sequence,j)+53000);
  RETAINED_CHECK("moved old private copy",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  RETAINED_CHECK("moved new private copy",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 atomic_fetch_or(&w->duplicated,1U<<slot);if(wait_bits(&w->duplicated,3))return 206;
 source[2][slot]=wanted(sequence,slot)+95000;source[3][slot]=wanted(sequence,slot)+97000;
 atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 207;
 source[0][slot]=wanted(sequence,slot)+99000;source[1][slot]=wanted(sequence,slot)+101000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 208;
 for(unsigned j=0;j<2;j++){
  RETAINED_CHECK("old shared aliases",source[0][j]==wanted(sequence,j)+99000&&moved[0][j]==wanted(sequence,j)+99000&&oldshared[j]==wanted(sequence,j)+99000&&oldreadonly[j]==wanted(sequence,j)+99000);
  RETAINED_CHECK("new shared aliases",source[1][j]==wanted(sequence,j)+101000&&moved[1][j]==wanted(sequence,j)+101000&&newshared[j]==wanted(sequence,j)+101000&&newreadonly[j]==wanted(sequence,j)+101000);
  RETAINED_CHECK("old source new private copy",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000));
  RETAINED_CHECK("new source new private copy",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000));
  RETAINED_CHECK("old destination private copy",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  RETAINED_CHECK("new destination private copy",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
  RETAINED_CHECK("external old private",oldprivate[j]==wanted(sequence,j)+(j==slot?42000:41000));
  RETAINED_CHECK("external new private",newprivate[j]==wanted(sequence,j)+(j==slot?52000:51000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 209;
 oldshared[slot]=wanted(sequence,slot)+43000;newshared[slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 210;
 for(unsigned j=0;j<2;j++){
  RETAINED_CHECK("old shared state restored",source[0][j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000);
  RETAINED_CHECK("new shared state restored",source[1][j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000);
 }
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%llu,%u,%u\n",sequence,slot,getpid(),getpgrp(),getuid(),(unsigned long long)oldst.st_dev,(unsigned long long)oldst.st_ino,(unsigned long long)newst.st_ino,checks,errors);
 int log=open("/output/retained-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 211;
 #ifdef RT_RETAINED_HOLD
 if(!errors){int held=RT_RETAINED_HOLD(source,target,all,&oldst,&newst,sequence,slot);if(held)return held<0?-held:0;}
#endif
 for(unsigned i=0;i<4;i++)if(munmap(source[i],4096))return 212;
 if(munmap(target,16384)||munmap(all,4096))return 213;return errors?214:0;
}
#undef RETAINED_CHECK
static int audit_retained(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 215;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 216;
 struct retained_window*all=retained_stages();if(all==MAP_FAILED)return 217;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].mapped)!=expected;errors+=atomic_load(&all[i].duplicated)!=expected;
  errors+=atomic_load(&all[i].copied)!=expected;errors+=atomic_load(&all[i].written)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,6,%d\n",count,errors);
 if(munmap(all,4096))return 218;return errors?219:0;
}
#ifndef RT_RETAINED_MAIN
#define RT_RETAINED_MAIN __wrap_main
#endif
int RT_RETAINED_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--retained-audit")?audit_retained():retained_protection_main(argc,argv);}
