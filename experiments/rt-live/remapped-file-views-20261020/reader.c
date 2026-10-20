// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int remap_views(int,int,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_INTERVAL_NEXT remap_views
#define RT_INTERVAL_MAIN retained_interval_main
#include "../mapping-interval-views-20261020/reader.c"
#undef RT_INTERVAL_NEXT
#undef RT_INTERVAL_MAIN
#include "state.h"
static struct remap_window*remap_stages(void)
{
 int fd=open("/remap-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
#define REMAP_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"remap seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int remap_views(int oldfd,int newfd,uint64_t*oldshared,uint64_t*oldreadonly,uint64_t*oldprivate,
                       uint64_t*newshared,uint64_t*newreadonly,uint64_t*newprivate,unsigned sequence,unsigned slot)
{
 struct remap_window*all=remap_stages();if(all==MAP_FAILED)return 221;struct remap_window*w=all+sequence;
 unsigned checks=0,errors=0;struct stat oldst={0},newst={0};
 REMAP_CHECK("old descriptor",fstat(oldfd,&oldst)==0&&oldst.st_size==4096);
 REMAP_CHECK("new descriptor",fstat(newfd,&newst)==0&&newst.st_size==4096);
 REMAP_CHECK("separate files",oldst.st_dev==newst.st_dev&&oldst.st_ino!=newst.st_ino);
 char*target=mmap(0,16384,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(target==MAP_FAILED)return 222;
 uint64_t*source[4],*moved[4];
 for(unsigned i=0;i<4;i++){
  source[i]=mmap(0,4096,PROT_READ|PROT_WRITE,i<2?MAP_SHARED:MAP_PRIVATE,i%2?newfd:oldfd,0);
  if(source[i]==MAP_FAILED)return 223;
  for(unsigned j=0;j<2;j++)REMAP_CHECK("initial bytes",source[i][j]==wanted(sequence,j)+(i%2?53000:43000));
 }
 source[2][slot]=wanted(sequence,slot)+71000;source[3][slot]=wanted(sequence,slot)+73000;
 atomic_fetch_or(&w->mapped,1U<<slot);if(wait_bits(&w->mapped,3))return 224;
 for(unsigned i=0;i<4;i++){
  moved[i]=(void*)(target+4096*i);
  void*p=mremap(source[i],4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED,moved[i]);
  REMAP_CHECK("move mapping",p==(void*)moved[i]);if(p!=(void*)moved[i])return 225;
 }
 for(unsigned i=0;i<4;i++){
  void*p=mmap(source[i],4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED_NOREPLACE,i%2?newfd:oldfd,0);
  REMAP_CHECK("old address released",p==(void*)source[i]);if(p!=(void*)source[i])return 226;
 }
 for(unsigned j=0;j<2;j++){
  REMAP_CHECK("moved old shared",moved[0][j]==wanted(sequence,j)+43000);
  REMAP_CHECK("moved new shared",moved[1][j]==wanted(sequence,j)+53000);
  REMAP_CHECK("moved old private",moved[2][j]==wanted(sequence,j)+(j==slot?71000:43000));
  REMAP_CHECK("moved new private",moved[3][j]==wanted(sequence,j)+(j==slot?73000:53000));
 }
 atomic_fetch_or(&w->moved,1U<<slot);if(wait_bits(&w->moved,3))return 227;
 moved[0][slot]=wanted(sequence,slot)+75000;moved[1][slot]=wanted(sequence,slot)+77000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 228;
 for(unsigned j=0;j<2;j++){
  REMAP_CHECK("moved old shared write",moved[0][j]==wanted(sequence,j)+75000&&oldshared[j]==wanted(sequence,j)+75000&&oldreadonly[j]==wanted(sequence,j)+75000);
  REMAP_CHECK("moved new shared write",moved[1][j]==wanted(sequence,j)+77000&&newshared[j]==wanted(sequence,j)+77000&&newreadonly[j]==wanted(sequence,j)+77000);
  for(unsigned i=0;i<4;i++)REMAP_CHECK("refilled address aliases",source[i][j]==wanted(sequence,j)+(i%2?77000:75000));
  REMAP_CHECK("moved old copy retained",moved[2][j]==wanted(sequence,j)+(j==slot?71000:43000));
  REMAP_CHECK("moved new copy retained",moved[3][j]==wanted(sequence,j)+(j==slot?73000:53000));
  REMAP_CHECK("external old private",oldprivate[j]==wanted(sequence,j)+(j==slot?42000:41000));
  REMAP_CHECK("external new private",newprivate[j]==wanted(sequence,j)+(j==slot?52000:51000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 229;
 oldshared[slot]=wanted(sequence,slot)+43000;newshared[slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 230;
 for(unsigned j=0;j<2;j++){
  REMAP_CHECK("old restored",moved[0][j]==wanted(sequence,j)+43000&&source[0][j]==wanted(sequence,j)+43000&&source[2][j]==wanted(sequence,j)+43000);
  REMAP_CHECK("new restored",moved[1][j]==wanted(sequence,j)+53000&&source[1][j]==wanted(sequence,j)+53000&&source[3][j]==wanted(sequence,j)+53000);
 }
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%llu,%u,%u\n",sequence,slot,getpid(),getpgrp(),getuid(),(unsigned long long)oldst.st_dev,(unsigned long long)oldst.st_ino,(unsigned long long)newst.st_ino,checks,errors);
 int log=open("/output/remap-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 231;
 for(unsigned i=0;i<4;i++)if(munmap(source[i],4096))return 232;
 if(munmap(target,16384)||munmap(all,4096))return 233;
#ifdef RT_REMAP_NEXT
 if(!errors){int rc=RT_REMAP_NEXT(oldfd,newfd,oldshared,oldreadonly,oldprivate,newshared,newreadonly,newprivate,sequence,slot);if(rc)return rc;}
#endif
 return errors?234:0;
}
#undef REMAP_CHECK
static int audit_remap(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 235;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 236;
 struct remap_window*all=remap_stages();if(all==MAP_FAILED)return 237;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].mapped)!=expected;errors+=atomic_load(&all[i].moved)!=expected;
  errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].checked)!=expected;
  errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);
 if(munmap(all,4096))return 238;return errors?239:0;
}
#ifndef RT_REMAP_MAIN
#define RT_REMAP_MAIN __wrap_main
#endif
int RT_REMAP_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--remap-audit")?audit_remap():retained_interval_main(argc,argv);}
