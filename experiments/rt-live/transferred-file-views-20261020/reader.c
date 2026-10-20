// SPDX-License-Identifier: GPL-2.0-only
#define RT_ORPHAN_EXEC retained_orphan_exec
#define RT_ORPHAN_MAIN retained_orphan_main
#include "../orphan-views-20261020/reader.c"
#undef RT_ORPHAN_EXEC
#undef RT_ORPHAN_MAIN
#include "state.h"
static struct transfer_window*transfer_stages(void)
{
 int fd=open("/transfer-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
#define TRANSFER_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"transfer seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int transferred_views(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 140;
 unsigned uid=getuid(),creator=atomic_load(&control->owner[0]),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=170)return 141;
 struct transfer_window*all=transfer_stages();if(all==MAP_FAILED)return 143;struct transfer_window*w=all+sequence;
 char published[80];snprintf(published,sizeof(published),"/transfer-files/window-%u",sequence);
 int fd=-1;
 if(!slot){
  fd=open(published,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC,0660);if(fd<0||ftruncate(fd,4096)||fchmod(fd,0660))return 144;
  uint64_t initial[]={wanted(sequence,0),wanted(sequence,1)};
  if(pwrite(fd,initial,sizeof(initial),0)!=sizeof(initial))return 145;
  atomic_store(&w->published,3);
 }else{
  if(wait_bits(&w->published,3))return 146;
  fd=open(published,O_RDWR|O_CLOEXEC);if(fd<0)return 147;
 }
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 148;
 if(!slot){if(fchmod(fd,0000)||unlink(published))return 149;atomic_store(&w->revoked,3);}
 if(wait_bits(&w->revoked,3))return 150;
 unsigned checks=0,errors=0;struct stat st={0};
 TRANSFER_CHECK("unprivileged credentials",uid!=0&&geteuid()==uid);
 TRANSFER_CHECK("close on exec descriptor",fcntl(fd,F_GETFD)==FD_CLOEXEC);
 TRANSFER_CHECK("new file identity",fstat(fd,&st)==0&&st.st_size==4096&&st.st_uid==creator&&(st.st_mode&0777)==0);
 TRANSFER_CHECK("distinct recipient credentials",slot==0?uid==creator:uid!=creator);
 errno=0;int named=open(published,O_RDWR|O_CLOEXEC),name_error=errno;
 TRANSFER_CHECK("published name removed",named<0&&name_error==ENOENT);if(named>=0)close(named);
 char path[80];snprintf(path,sizeof(path),"/proc/self/fd/%d",fd);errno=0;int reopened=open(path,O_RDWR|O_CLOEXEC),open_error=errno;
 TRANSFER_CHECK("fresh open refused",reopened<0&&open_error==EACCES);if(reopened>=0)close(reopened);
 uint64_t*shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint64_t*readonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 147;
 for(unsigned i=0;i<2;i++)TRANSFER_CHECK("initial private bytes",private[i]==wanted(sequence,i));
 private[slot]=wanted(sequence,slot)+32000;
 atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 149;
 shared[slot]=wanted(sequence,slot)+33000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 150;
 uint64_t file[2]={0};TRANSFER_CHECK("descriptor authority",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  TRANSFER_CHECK("shared writes",shared[i]==wanted(sequence,i)+33000);
  TRANSFER_CHECK("readonly writes",readonly[i]==wanted(sequence,i)+33000);
  TRANSFER_CHECK("descriptor writes",file[i]==wanted(sequence,i)+33000);
  TRANSFER_CHECK("private copies",private[i]==wanted(sequence,i)+(i==slot?32000:0));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 151;
 TRANSFER_CHECK("descriptor closed",close(fd)==0);atomic_fetch_or(&w->closed,1U<<slot);if(wait_bits(&w->closed,3))return 152;
 for(unsigned i=0;i<2;i++){
  TRANSFER_CHECK("shared after both close",shared[i]==wanted(sequence,i)+33000);
  TRANSFER_CHECK("readonly after both close",readonly[i]==wanted(sequence,i)+33000);
  TRANSFER_CHECK("private after both close",private[i]==wanted(sequence,i)+(i==slot?32000:0));
 }
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%u,%llu,%llu,%u,%u\n",sequence,slot,getpid(),getpgrp(),uid,creator,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,checks,errors);
 int log=open("/output/transfer-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 153;
 if(munmap(shared,4096)||munmap(readonly,4096)||munmap(private,4096))return 154;
 atomic_fetch_or(&w->finished,1U<<slot);if(wait_bits(&w->finished,3))return 155;
 if(munmap(all,8192))return 156;return errors?157:0;
}
#undef TRANSFER_CHECK
static int audit_transfer(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 158;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 159;
 struct transfer_window*all=transfer_stages();if(all==MAP_FAILED)return 160;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].published)!=expected;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].revoked)!=expected;errors+=atomic_load(&all[i].copied)!=expected;
  errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].checked)!=expected;
  errors+=atomic_load(&all[i].closed)!=expected;errors+=atomic_load(&all[i].finished)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,8,%d\n",count,errors);
 if(munmap(all,8192))return 161;return errors?162:0;
}
#ifndef RT_TRANSFER_EXEC
#define RT_TRANSFER_EXEC __wrap_execv
#endif
#ifndef RT_TRANSFER_MAIN
#define RT_TRANSFER_MAIN __wrap_main
#endif
int RT_TRANSFER_EXEC(const char*path,char*const argv[])
{if(getenv("RT_PAGE_READER")){int error=transferred_views();if(error)_exit(error);}return retained_orphan_exec(path,argv);}
int RT_TRANSFER_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--transfer-audit")?audit_transfer():retained_orphan_main(argc,argv);}
