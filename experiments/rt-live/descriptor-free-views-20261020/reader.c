// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
struct retained_window;struct stat;
static int hold_views(uint64_t**,char*,struct retained_window*,const struct stat*,const struct stat*,unsigned,unsigned);
static int closed_views(uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_RETAINED_HOLD hold_views
#define RT_REBOUND_AFTER_CLOSE closed_views
#define RT_RETAINED_MAIN retained_address_main
#include "../retained-address-views-20261020/reader.c"
#undef RT_RETAINED_HOLD
#undef RT_REBOUND_AFTER_CLOSE
#undef RT_RETAINED_MAIN
#include <dirent.h>
#include "state.h"
static struct {uint64_t*source[4];char*target;struct retained_window*all;struct stat oldst,newst;unsigned sequence,slot,active;} held;
static int hold_views(uint64_t**source,char*target,struct retained_window*all,const struct stat*oldst,const struct stat*newst,unsigned sequence,unsigned slot)
{
 if(held.active)return -221;for(unsigned i=0;i<4;i++)held.source[i]=source[i];
 held.target=target;held.all=all;held.oldst=*oldst;held.newst=*newst;held.sequence=sequence;held.slot=slot;held.active=1;return 1;
}
static struct fdclosed_window*fdclosed_stages(void)
{
 int fd=open("/fdclosed-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int descriptor_refs(unsigned*old,unsigned*new)
{
 *old=*new=0;DIR*d=opendir("/proc/self/fd");if(!d)return -1;struct dirent*entry;
 while((entry=readdir(d))){
  char*end=0;long fd=strtol(entry->d_name,&end,10);if(!*entry->d_name||*end||fd<0)continue;
  struct stat st;if(fstat(fd,&st)){closedir(d);return -1;}
  *old+=st.st_dev==held.oldst.st_dev&&st.st_ino==held.oldst.st_ino;
  *new+=st.st_dev==held.newst.st_dev&&st.st_ino==held.newst.st_ino;
 }
 return closedir(d);
}
#define FDCLOSED_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"fdclosed seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int closed_views(uint64_t*oldshared,uint64_t*oldreadonly,uint64_t*oldprivate,
                        uint64_t*newshared,uint64_t*newreadonly,uint64_t*newprivate,unsigned sequence,unsigned slot)
{
 struct fdclosed_window*all=fdclosed_stages();if(all==MAP_FAILED)return 222;struct fdclosed_window*w=all+sequence;
 unsigned checks=0,errors=0,oldrefs=0,newrefs=0;FDCLOSED_CHECK("held mapping context",held.active&&held.sequence==sequence&&held.slot==slot);
 if(!held.active)return 223;if(descriptor_refs(&oldrefs,&newrefs))return 224;
 FDCLOSED_CHECK("no old file descriptors",oldrefs==0);FDCLOSED_CHECK("no new file descriptors",newrefs==0);
 uint64_t**source=held.source;uint64_t*moved[4];for(unsigned i=0;i<4;i++)moved[i]=(void*)(held.target+4096*i);
 for(unsigned j=0;j<2;j++){
  FDCLOSED_CHECK("old shared after closes",source[0][j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000);
  FDCLOSED_CHECK("new shared after closes",source[1][j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000);
  FDCLOSED_CHECK("old retained source private",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000));
  FDCLOSED_CHECK("new retained source private",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000));
  FDCLOSED_CHECK("old moved private",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  FDCLOSED_CHECK("new moved private",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 225;
 source[0][slot]=wanted(sequence,slot)+103000;source[1][slot]=wanted(sequence,slot)+105000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 226;
 for(unsigned j=0;j<2;j++){
  FDCLOSED_CHECK("old shared write without descriptors",source[0][j]==wanted(sequence,j)+103000&&moved[0][j]==wanted(sequence,j)+103000&&oldshared[j]==wanted(sequence,j)+103000&&oldreadonly[j]==wanted(sequence,j)+103000);
  FDCLOSED_CHECK("new shared write without descriptors",source[1][j]==wanted(sequence,j)+105000&&moved[1][j]==wanted(sequence,j)+105000&&newshared[j]==wanted(sequence,j)+105000&&newreadonly[j]==wanted(sequence,j)+105000);
  FDCLOSED_CHECK("old retained copy independent",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000));
  FDCLOSED_CHECK("new retained copy independent",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000));
  FDCLOSED_CHECK("old moved copy independent",moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  FDCLOSED_CHECK("new moved copy independent",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
  FDCLOSED_CHECK("original old private copy",oldprivate[j]==wanted(sequence,j)+(j==slot?42000:41000));
  FDCLOSED_CHECK("original new private copy",newprivate[j]==wanted(sequence,j)+(j==slot?52000:51000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 227;
 source[0][slot]=wanted(sequence,slot)+43000;source[1][slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 228;
 for(unsigned j=0;j<2;j++){
  FDCLOSED_CHECK("old shared restored",source[0][j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000&&oldreadonly[j]==wanted(sequence,j)+43000);
  FDCLOSED_CHECK("new shared restored",source[1][j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000&&newreadonly[j]==wanted(sequence,j)+53000);
 }
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%llu,%u,%u,%u,%u\n",sequence,slot,getpid(),getpgrp(),getuid(),(unsigned long long)held.oldst.st_dev,(unsigned long long)held.oldst.st_ino,(unsigned long long)held.newst.st_ino,checks,errors,oldrefs,newrefs);
 int log=open("/output/fdclosed-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 229;
#ifdef RT_FDCLOSED_AFTER_CHECKED
 if(!errors){int locked=RT_FDCLOSED_AFTER_CHECKED(source,moved,oldshared,oldreadonly,oldprivate,newshared,newreadonly,newprivate,sequence,slot);if(locked)return locked;}
#endif
 for(unsigned i=0;i<4;i++)if(munmap(source[i],4096))return 230;
 if(munmap(held.target,16384)||munmap(held.all,4096)||munmap(all,4096))return 231;held.active=0;return errors?232:0;
}
#undef FDCLOSED_CHECK
static int audit_fdclosed(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 233;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 234;
 struct fdclosed_window*all=fdclosed_stages();if(all==MAP_FAILED)return 235;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].written)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,4,%d\n",count,errors);
 if(munmap(all,4096))return 236;return errors?237:0;
}
#ifndef RT_FDCLOSED_MAIN
#define RT_FDCLOSED_MAIN __wrap_main
#endif
int RT_FDCLOSED_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--fdclosed-audit")?audit_fdclosed():retained_address_main(argc,argv);}
