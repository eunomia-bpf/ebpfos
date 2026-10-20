// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int fixed_views(int,int,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_REBOUND_FIXED fixed_views
#define RT_REBOUND_MAIN retained_rebound_main
#include "../rebound-file-views-20261020/reader.c"
#undef RT_REBOUND_FIXED
#undef RT_REBOUND_MAIN
#include "state.h"
static struct fixed_window*fixed_stages(void)
{
 int fd=open("/fixed-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
#define FIXED_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"fixed seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int fixed_views(int oldfd,int newfd,uint64_t*address,uint64_t*oldreadonly,uint64_t*oldprivate,
                       uint64_t*newshared,uint64_t*newreadonly,uint64_t*newprivate,unsigned sequence,unsigned slot)
{
 struct fixed_window*all=fixed_stages();if(all==MAP_FAILED)return 231;struct fixed_window*w=all+sequence;
 unsigned checks=0,errors=0;struct stat oldst={0},newst={0};
 FIXED_CHECK("old descriptor",fstat(oldfd,&oldst)==0&&oldst.st_size==4096);
 FIXED_CHECK("new descriptor",fstat(newfd,&newst)==0&&newst.st_size==4096);
 FIXED_CHECK("separate objects",oldst.st_dev==newst.st_dev&&oldst.st_ino!=newst.st_ino);
 errno=0;void*collision=mmap(address,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED_NOREPLACE,newfd,0);int error=errno;
 FIXED_CHECK("occupied address refusal",collision==MAP_FAILED&&error==EEXIST);if(collision!=MAP_FAILED){munmap(collision,4096);return 232;}
 for(unsigned i=0;i<2;i++){
  FIXED_CHECK("old address preserved",address[i]==wanted(sequence,i)+43000);
  FIXED_CHECK("old alias preserved",oldreadonly[i]==wanted(sequence,i)+43000);
  FIXED_CHECK("new shared preserved",newshared[i]==wanted(sequence,i)+53000);
  FIXED_CHECK("new alias preserved",newreadonly[i]==wanted(sequence,i)+53000);
  FIXED_CHECK("old private preserved",oldprivate[i]==wanted(sequence,i)+(i==slot?42000:41000));
  FIXED_CHECK("new private preserved",newprivate[i]==wanted(sequence,i)+(i==slot?52000:51000));
 }
 void*replaced=mmap(address,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,newfd,0);
 FIXED_CHECK("new object at exact address",replaced==(void*)address);if(replaced!=(void*)address)return 233;
 for(unsigned i=0;i<2;i++){
  FIXED_CHECK("new address contents",address[i]==wanted(sequence,i)+53000);
  FIXED_CHECK("old alias still old",oldreadonly[i]==wanted(sequence,i)+43000);
 }
 atomic_fetch_or(&w->mapped,1U<<slot);if(wait_bits(&w->mapped,3))return 234;
 address[slot]=wanted(sequence,slot)+55000;
 atomic_fetch_or(&w->new_written,1U<<slot);if(wait_bits(&w->new_written,3))return 235;
 for(unsigned i=0;i<2;i++){
  FIXED_CHECK("new address writes",address[i]==wanted(sequence,i)+55000);
  FIXED_CHECK("new shared writes",newshared[i]==wanted(sequence,i)+55000);
  FIXED_CHECK("new readonly writes",newreadonly[i]==wanted(sequence,i)+55000);
  FIXED_CHECK("old object unchanged",oldreadonly[i]==wanted(sequence,i)+43000);
  FIXED_CHECK("old copy unchanged",oldprivate[i]==wanted(sequence,i)+(i==slot?42000:41000));
  FIXED_CHECK("new copy unchanged",newprivate[i]==wanted(sequence,i)+(i==slot?52000:51000));
 }
 void*restored=mmap(address,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,oldfd,0);
 FIXED_CHECK("old object at exact address",restored==(void*)address);if(restored!=(void*)address)return 236;
 for(unsigned i=0;i<2;i++){
  FIXED_CHECK("restored address contents",address[i]==wanted(sequence,i)+43000);
  FIXED_CHECK("restored old alias",oldreadonly[i]==wanted(sequence,i)+43000);
 }
 atomic_fetch_or(&w->returned,1U<<slot);if(wait_bits(&w->returned,3))return 237;
 address[slot]=wanted(sequence,slot)+45000;
 atomic_fetch_or(&w->old_written,1U<<slot);if(wait_bits(&w->old_written,3))return 238;
 for(unsigned i=0;i<2;i++){
  FIXED_CHECK("old address writes",address[i]==wanted(sequence,i)+45000);
  FIXED_CHECK("old readonly writes",oldreadonly[i]==wanted(sequence,i)+45000);
  FIXED_CHECK("new shared retained",newshared[i]==wanted(sequence,i)+55000);
  FIXED_CHECK("new readonly retained",newreadonly[i]==wanted(sequence,i)+55000);
  FIXED_CHECK("old private retained",oldprivate[i]==wanted(sequence,i)+(i==slot?42000:41000));
  FIXED_CHECK("new private retained",newprivate[i]==wanted(sequence,i)+(i==slot?52000:51000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 239;
 address[slot]=wanted(sequence,slot)+43000;newshared[slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 240;
 for(unsigned i=0;i<2;i++){
  FIXED_CHECK("old state restored",address[i]==wanted(sequence,i)+43000);
  FIXED_CHECK("old alias restored",oldreadonly[i]==wanted(sequence,i)+43000);
  FIXED_CHECK("new state restored",newshared[i]==wanted(sequence,i)+53000);
  FIXED_CHECK("new alias restored",newreadonly[i]==wanted(sequence,i)+53000);
 }
#ifdef RT_FIXED_NEXT
 int next=RT_FIXED_NEXT(oldfd,newfd,address,oldreadonly,oldprivate,newshared,newreadonly,newprivate,sequence,slot);
 if(next)return next;
#endif
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%llu,%u,%u\n",sequence,slot,getpid(),getpgrp(),getuid(),(unsigned long long)oldst.st_dev,(unsigned long long)oldst.st_ino,(unsigned long long)newst.st_ino,checks,errors);
 int log=open("/output/fixed-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 241;
 if(munmap(all,8192))return 242;return errors?243:0;
}
#undef FIXED_CHECK
static int audit_fixed(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 244;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 245;
 struct fixed_window*all=fixed_stages();if(all==MAP_FAILED)return 246;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].mapped)!=expected;errors+=atomic_load(&all[i].new_written)!=expected;
  errors+=atomic_load(&all[i].returned)!=expected;errors+=atomic_load(&all[i].old_written)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,6,%d\n",count,errors);
 if(munmap(all,8192))return 247;return errors?248:0;
}
#ifndef RT_FIXED_MAIN
#define RT_FIXED_MAIN __wrap_main
#endif
int RT_FIXED_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--fixed-audit")?audit_fixed():retained_rebound_main(argc,argv);}
