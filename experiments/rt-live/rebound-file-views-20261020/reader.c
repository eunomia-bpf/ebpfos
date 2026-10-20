// SPDX-License-Identifier: GPL-2.0-only
#define RT_TRANSFER_EXEC retained_transfer_exec
#define RT_TRANSFER_MAIN retained_transfer_main
#include "../transferred-file-views-20261020/reader.c"
#undef RT_TRANSFER_EXEC
#undef RT_TRANSFER_MAIN
#include "state.h"
static struct rebound_window*rebound_stages(void)
{
 int fd=open("/rebound-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int rebound_create(const char*path,unsigned sequence,unsigned offset)
{
 int fd=open(path,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC,0660);if(fd<0)return -1;
 uint64_t initial[]={wanted(sequence,0)+offset,wanted(sequence,1)+offset};
 if(ftruncate(fd,4096)||fchmod(fd,0660)||pwrite(fd,initial,sizeof(initial),0)!=sizeof(initial)){close(fd);return -1;}
 return fd;
}
#define REBOUND_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"rebound seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int rebound_views(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 163;
 unsigned uid=getuid(),creator=atomic_load(&control->owner[0]),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=170)return 164;
 struct rebound_window*all=rebound_stages();if(all==MAP_FAILED)return 165;struct rebound_window*w=all+sequence;
 char name[80],temporary[80];snprintf(name,sizeof(name),"/rebound-files/window-%u",sequence);snprintf(temporary,sizeof(temporary),"/rebound-files/replacement-%u",sequence);
 int oldfd=-1,newfd=-1;
 if(!slot){oldfd=rebound_create(name,sequence,41000);if(oldfd<0)return 166;atomic_store(&w->published,3);}
 else{if(wait_bits(&w->published,3))return 167;oldfd=open(name,O_RDWR|O_CLOEXEC);if(oldfd<0)return 168;}
 uint64_t*oldshared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,oldfd,0);
 uint64_t*oldreadonly=mmap(0,4096,PROT_READ,MAP_SHARED,oldfd,0);
 uint64_t*oldprivate=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,oldfd,0);
 if(oldshared==MAP_FAILED||oldreadonly==MAP_FAILED||oldprivate==MAP_FAILED)return 169;
 atomic_fetch_or(&w->opened,1U<<slot);if(wait_bits(&w->opened,3))return 170;
 unsigned checks=0,errors=0;
 REBOUND_CHECK("unprivileged credentials",uid!=0&&geteuid()==uid);
 for(unsigned i=0;i<2;i++)REBOUND_CHECK("old private initial",oldprivate[i]==wanted(sequence,i)+41000);
 oldprivate[slot]=wanted(sequence,slot)+42000;
 atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 171;
 if(!slot){newfd=rebound_create(temporary,sequence,51000);if(newfd<0||rename(temporary,name))return 172;atomic_store(&w->replaced,3);}
 else{if(wait_bits(&w->replaced,3))return 173;newfd=open(name,O_RDWR|O_CLOEXEC);if(newfd<0)return 174;}
 struct stat oldst={0},newst={0};
 REBOUND_CHECK("old object retained",fstat(oldfd,&oldst)==0&&oldst.st_size==4096&&oldst.st_nlink==0&&oldst.st_uid==creator);
 REBOUND_CHECK("new object published",fstat(newfd,&newst)==0&&newst.st_size==4096&&newst.st_nlink==1&&newst.st_uid==creator);
 REBOUND_CHECK("different objects at same name",oldst.st_dev==newst.st_dev&&oldst.st_ino!=newst.st_ino);
 uint64_t*newshared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,newfd,0);
 uint64_t*newreadonly=mmap(0,4096,PROT_READ,MAP_SHARED,newfd,0);
 uint64_t*newprivate=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,newfd,0);
 if(newshared==MAP_FAILED||newreadonly==MAP_FAILED||newprivate==MAP_FAILED)return 175;
 for(unsigned i=0;i<2;i++)REBOUND_CHECK("new private initial",newprivate[i]==wanted(sequence,i)+51000);
 newprivate[slot]=wanted(sequence,slot)+52000;
 atomic_fetch_or(&w->reopened,1U<<slot);if(wait_bits(&w->reopened,3))return 176;
 oldshared[slot]=wanted(sequence,slot)+43000;newshared[slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 177;
 uint64_t oldfile[2]={0},newfile[2]={0};
 REBOUND_CHECK("old descriptor state",pread(oldfd,oldfile,sizeof(oldfile),0)==sizeof(oldfile));
 REBOUND_CHECK("new descriptor state",pread(newfd,newfile,sizeof(newfile),0)==sizeof(newfile));
 for(unsigned i=0;i<2;i++){
  REBOUND_CHECK("old shared",oldshared[i]==wanted(sequence,i)+43000);
  REBOUND_CHECK("old readonly",oldreadonly[i]==wanted(sequence,i)+43000);
  REBOUND_CHECK("old descriptor",oldfile[i]==wanted(sequence,i)+43000);
  REBOUND_CHECK("old private",oldprivate[i]==wanted(sequence,i)+(i==slot?42000:41000));
  REBOUND_CHECK("new shared",newshared[i]==wanted(sequence,i)+53000);
  REBOUND_CHECK("new readonly",newreadonly[i]==wanted(sequence,i)+53000);
  REBOUND_CHECK("new descriptor",newfile[i]==wanted(sequence,i)+53000);
  REBOUND_CHECK("new private",newprivate[i]==wanted(sequence,i)+(i==slot?52000:51000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 178;
#ifdef RT_REBOUND_FIXED
 int fixed=RT_REBOUND_FIXED(oldfd,newfd,oldshared,oldreadonly,oldprivate,newshared,newreadonly,newprivate,sequence,slot);
 if(fixed)return fixed;
#endif
 if(!slot&&unlink(name))return 179;
 REBOUND_CHECK("old descriptor closed",close(oldfd)==0);REBOUND_CHECK("new descriptor closed",close(newfd)==0);
 atomic_fetch_or(&w->closed,1U<<slot);if(wait_bits(&w->closed,3))return 180;
 errno=0;int named=open(name,O_RDWR|O_CLOEXEC),name_error=errno;
 REBOUND_CHECK("new name removed",named<0&&name_error==ENOENT);if(named>=0)close(named);
 for(unsigned i=0;i<2;i++){
  REBOUND_CHECK("old shared after closes",oldshared[i]==wanted(sequence,i)+43000);
  REBOUND_CHECK("old readonly after closes",oldreadonly[i]==wanted(sequence,i)+43000);
  REBOUND_CHECK("old private after closes",oldprivate[i]==wanted(sequence,i)+(i==slot?42000:41000));
  REBOUND_CHECK("new shared after closes",newshared[i]==wanted(sequence,i)+53000);
  REBOUND_CHECK("new readonly after closes",newreadonly[i]==wanted(sequence,i)+53000);
  REBOUND_CHECK("new private after closes",newprivate[i]==wanted(sequence,i)+(i==slot?52000:51000));
 }
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%llu,%llu,%llu,%u,%u\n",sequence,slot,getpid(),getpgrp(),uid,creator,(unsigned long long)oldst.st_dev,(unsigned long long)oldst.st_ino,(unsigned long long)newst.st_ino,checks,errors);
 int log=open("/output/rebound-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 181;
 #ifdef RT_REBOUND_AFTER_CLOSE
 if(!errors){int closed=RT_REBOUND_AFTER_CLOSE(oldshared,oldreadonly,oldprivate,newshared,newreadonly,newprivate,sequence,slot);if(closed)return closed;}
#endif
 if(munmap(oldshared,4096)||munmap(oldreadonly,4096)||munmap(oldprivate,4096)||munmap(newshared,4096)||munmap(newreadonly,4096)||munmap(newprivate,4096))return 182;
 atomic_fetch_or(&w->finished,1U<<slot);if(wait_bits(&w->finished,3))return 183;
 if(munmap(all,8192))return 184;return errors?185:0;
}
#undef REBOUND_CHECK
static int audit_rebound(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 186;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 187;
 struct rebound_window*all=rebound_stages();if(all==MAP_FAILED)return 188;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].published)!=expected;errors+=atomic_load(&all[i].opened)!=expected;errors+=atomic_load(&all[i].copied)!=expected;
  errors+=atomic_load(&all[i].replaced)!=expected;errors+=atomic_load(&all[i].reopened)!=expected;errors+=atomic_load(&all[i].written)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].closed)!=expected;errors+=atomic_load(&all[i].finished)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,9,%d\n",count,errors);
 if(munmap(all,8192))return 189;return errors?190:0;
}
int __wrap_execv(const char*path,char*const argv[])
{if(getenv("RT_PAGE_READER")){int error=rebound_views();if(error)_exit(error);}return retained_transfer_exec(path,argv);}
#ifndef RT_REBOUND_MAIN
#define RT_REBOUND_MAIN __wrap_main
#endif
int RT_REBOUND_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--rebound-audit")?audit_rebound():retained_transfer_main(argc,argv);}
