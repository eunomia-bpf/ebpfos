// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int interval_views(int,int,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_FIXED_NEXT interval_views
#define RT_FIXED_MAIN retained_fixed_main
#include "../fixed-address-views-20261020/reader.c"
#undef RT_FIXED_NEXT
#undef RT_FIXED_MAIN
#include "state.h"
static struct interval_window*interval_stages(void)
{
 int fd=open("/interval-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
#define INTERVAL_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"interval seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int interval_views(int oldfd,int newfd,uint64_t*oldshared,uint64_t*oldreadonly,uint64_t*oldprivate,
                          uint64_t*newshared,uint64_t*newreadonly,uint64_t*newprivate,unsigned sequence,unsigned slot)
{
 struct interval_window*all=interval_stages();if(all==MAP_FAILED)return 201;struct interval_window*w=all+sequence;
 unsigned checks=0,errors=0;struct stat oldst={0},newst={0};
 INTERVAL_CHECK("old descriptor",fstat(oldfd,&oldst)==0&&oldst.st_size==4096);
 INTERVAL_CHECK("new descriptor",fstat(newfd,&newst)==0&&newst.st_size==4096);
 INTERVAL_CHECK("separate inodes",oldst.st_dev==newst.st_dev&&oldst.st_ino!=newst.st_ino);
 char*base=mmap(0,16384,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(base==MAP_FAILED)return 202;
 uint64_t*page[4];
 for(unsigned i=0;i<4;i++){
  page[i]=(void*)(base+i*4096);void*p=mmap(page[i],4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,i%2?newfd:oldfd,0);
  INTERVAL_CHECK("initial file mapping",p==(void*)page[i]);if(p!=(void*)page[i])return 203;
 }
 for(unsigned i=0;i<2;i++){
  INTERVAL_CHECK("left old bytes",page[0][i]==wanted(sequence,i)+43000);
  INTERVAL_CHECK("middle new bytes",page[1][i]==wanted(sequence,i)+53000);
  INTERVAL_CHECK("middle old bytes",page[2][i]==wanted(sequence,i)+43000);
  INTERVAL_CHECK("right new bytes",page[3][i]==wanted(sequence,i)+53000);
 }
 atomic_fetch_or(&w->mapped,1U<<slot);if(wait_bits(&w->mapped,3))return 204;
 page[2][slot]=wanted(sequence,slot)+63000;page[1][slot]=wanted(sequence,slot)+65000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 205;
 for(unsigned i=0;i<2;i++){
  INTERVAL_CHECK("old alias write",page[0][i]==wanted(sequence,i)+63000&&page[2][i]==wanted(sequence,i)+63000);
  INTERVAL_CHECK("new alias write",page[1][i]==wanted(sequence,i)+65000&&page[3][i]==wanted(sequence,i)+65000);
 }
 INTERVAL_CHECK("unmap across two file mappings",munmap(base+4096,8192)==0);
 for(unsigned i=0;i<2;i++){
  INTERVAL_CHECK("left mapping survives",page[0][i]==wanted(sequence,i)+63000);
  INTERVAL_CHECK("right mapping survives",page[3][i]==wanted(sequence,i)+65000);
 }
 for(unsigned i=1;i<=2;i++){
  void*p=mmap(page[i],4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED_NOREPLACE,i==1?oldfd:newfd,0);
  INTERVAL_CHECK("refill interval without replacement",p==(void*)page[i]);if(p!=(void*)page[i])return 206;
 }
 for(unsigned i=0;i<2;i++){
  INTERVAL_CHECK("refilled old object",page[1][i]==wanted(sequence,i)+63000);
  INTERVAL_CHECK("refilled new object",page[2][i]==wanted(sequence,i)+65000);
 }
 atomic_fetch_or(&w->reopened,1U<<slot);if(wait_bits(&w->reopened,3))return 207;
 page[1][slot]=wanted(sequence,slot)+67000;page[2][slot]=wanted(sequence,slot)+69000;
 atomic_fetch_or(&w->refilled,1U<<slot);if(wait_bits(&w->refilled,3))return 208;
 for(unsigned i=0;i<2;i++){
  INTERVAL_CHECK("old interval aliases",page[0][i]==wanted(sequence,i)+67000&&page[1][i]==wanted(sequence,i)+67000);
  INTERVAL_CHECK("new interval aliases",page[2][i]==wanted(sequence,i)+69000&&page[3][i]==wanted(sequence,i)+69000);
  INTERVAL_CHECK("external old aliases",oldshared[i]==wanted(sequence,i)+67000&&oldreadonly[i]==wanted(sequence,i)+67000);
  INTERVAL_CHECK("external new aliases",newshared[i]==wanted(sequence,i)+69000&&newreadonly[i]==wanted(sequence,i)+69000);
  INTERVAL_CHECK("old private copy",oldprivate[i]==wanted(sequence,i)+(i==slot?42000:41000));
  INTERVAL_CHECK("new private copy",newprivate[i]==wanted(sequence,i)+(i==slot?52000:51000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 209;
 oldshared[slot]=wanted(sequence,slot)+43000;newshared[slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 210;
 for(unsigned i=0;i<2;i++){
  INTERVAL_CHECK("old state restored",page[0][i]==wanted(sequence,i)+43000&&page[1][i]==wanted(sequence,i)+43000);
  INTERVAL_CHECK("new state restored",page[2][i]==wanted(sequence,i)+53000&&page[3][i]==wanted(sequence,i)+53000);
 }
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%llu,%u,%u\n",sequence,slot,getpid(),getpgrp(),getuid(),(unsigned long long)oldst.st_dev,(unsigned long long)oldst.st_ino,(unsigned long long)newst.st_ino,checks,errors);
 int log=open("/output/interval-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 211;
 if(munmap(base,16384)||munmap(all,4096))return 212;
#ifdef RT_INTERVAL_NEXT
 if(!errors){int rc=RT_INTERVAL_NEXT(oldfd,newfd,oldshared,oldreadonly,oldprivate,newshared,newreadonly,newprivate,sequence,slot);if(rc)return rc;}
#endif
 return errors?213:0;
}
#undef INTERVAL_CHECK
static int audit_interval(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 214;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 215;
 struct interval_window*all=interval_stages();if(all==MAP_FAILED)return 216;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].mapped)!=expected;errors+=atomic_load(&all[i].written)!=expected;
  errors+=atomic_load(&all[i].reopened)!=expected;errors+=atomic_load(&all[i].refilled)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,6,%d\n",count,errors);
 if(munmap(all,4096))return 217;return errors?218:0;
}
#ifndef RT_INTERVAL_MAIN
#define RT_INTERVAL_MAIN __wrap_main
#endif
int RT_INTERVAL_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--interval-audit")?audit_interval():retained_fixed_main(argc,argv);}
