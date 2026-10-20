// SPDX-License-Identifier: GPL-2.0-only
#define RT_COW_EXEC retained_cow_exec
#define RT_COW_MAIN retained_cow_main
#include "../shared-cow-views-20261020/reader.c"
#undef RT_COW_EXEC
#undef RT_COW_MAIN
#include "state.h"
#include <limits.h>
static int seal_fd(unsigned sequence)
{
 const char *text=getenv("RT_SEAL_FDS");if(!text)return -1;
 for(unsigned i=0;i<=sequence;i++){
  char *end;errno=0;long fd=strtol(text,&end,10);
  if(errno||end==text||fd<0||fd>INT_MAX)return -1;
  if(i==sequence)return fd;
  if(*end!=',')return -1;text=end+1;
 }
 return -1;
}
static struct seal_window*stages(void)
{
 int fd=open("/sealed-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int sealed(void)
{
 struct shared *control=map_shared(0);if(control==MAP_FAILED)return 190;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=SEAL_WINDOWS)return 191;
 int fd=seal_fd(sequence);struct stat st;if(fd<0||fstat(fd,&st)||st.st_size!=4096)return 192;
 struct seal_window *all=stages();if(all==MAP_FAILED)return 193;
 struct seal_window *w=all+sequence;
 uint64_t *shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(shared==MAP_FAILED)return 194;
 unsigned checks=0,errors=0,busy=0;uint64_t values[2];
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"seal sequence %u slot %u %s errno %d\n",sequence,slot,label,errno);}}while(0)
 CHECK("initial seals",fcntl(fd,F_GET_SEALS)==0);
 shared[slot]=wanted(sequence,slot);atomic_fetch_or(&w->ready,1U<<slot);
 if(wait_bits(&w->ready,3))return 195;
 if(!slot){
  errno=0;CHECK("live write seal busy",fcntl(fd,F_ADD_SEALS,F_SEAL_WRITE)==-1&&errno==EBUSY);busy=1;
  CHECK("future write seal",fcntl(fd,F_ADD_SEALS,F_SEAL_FUTURE_WRITE)==0);
  atomic_fetch_or(&w->future,1);
 }else{if(wait_bits(&w->future,1))return 196;atomic_fetch_or(&w->future,2);}
 if(wait_bits(&w->future,3))return 197;
 CHECK("future visible",fcntl(fd,F_GET_SEALS)==F_SEAL_FUTURE_WRITE);
 errno=0;void*bad=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 CHECK("new shared write refused",bad==MAP_FAILED&&errno==EPERM);if(bad!=MAP_FAILED)munmap(bad,4096);
 uint64_t other=999;errno=0;CHECK("future pwrite refused",pwrite(fd,&other,sizeof(other),0)==-1&&errno==EPERM);
 shared[slot]=wanted(sequence,slot)+1000;atomic_fetch_or(&w->dirty,1U<<slot);
 if(wait_bits(&w->dirty,3))return 198;
 CHECK("file read",pread(fd,values,sizeof(values),0)==sizeof(values));
 for(unsigned i=0;i<2;i++){CHECK("old alias writable",shared[i]==wanted(sequence,i)+1000);CHECK("file follows old alias",values[i]==wanted(sequence,i)+1000);}
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 uint64_t*readonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);if(private==MAP_FAILED||readonly==MAP_FAILED)return 199;
 private[slot]=UINT64_C(0xbad000)+slot;
 CHECK("private write",private[slot]==UINT64_C(0xbad000)+slot);
 for(unsigned i=0;i<2;i++)CHECK("private does not change shared",readonly[i]==wanted(sequence,i)+1000);
 errno=0;CHECK("future protection upgrade refused",mprotect(readonly,4096,PROT_READ|PROT_WRITE)==-1&&errno==EACCES);
 if(munmap(private,4096)||munmap(readonly,4096)||munmap(shared,4096))return 200;
 atomic_fetch_or(&w->unmapped,1U<<slot);if(wait_bits(&w->unmapped,3))return 201;
 if(!slot){CHECK("final write seal after drain",fcntl(fd,F_ADD_SEALS,FINAL_SEALS)==0);atomic_fetch_or(&w->complete,1);}
 else{if(wait_bits(&w->complete,1))return 202;atomic_fetch_or(&w->complete,2);}
 if(wait_bits(&w->complete,3))return 203;
 CHECK("final seals visible",fcntl(fd,F_GET_SEALS)==FINAL_SEALS);
 readonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);if(readonly==MAP_FAILED)return 204;
 for(unsigned i=0;i<2;i++)CHECK("sealed shared values",readonly[i]==wanted(sequence,i)+1000);
 errno=0;CHECK("sealed protection upgrade refused",mprotect(readonly,4096,PROT_READ|PROT_WRITE)==-1&&errno==EACCES);
 errno=0;bad=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 CHECK("sealed shared write refused",bad==MAP_FAILED&&errno==EPERM);if(bad!=MAP_FAILED)munmap(bad,4096);
 errno=0;CHECK("sealed pwrite refused",pwrite(fd,&other,sizeof(other),0)==-1&&errno==EPERM);
 errno=0;CHECK("grow refused",ftruncate(fd,8192)==-1&&errno==EPERM);
 errno=0;CHECK("shrink refused",ftruncate(fd,0)==-1&&errno==EPERM);
 errno=0;CHECK("seal changes refused",fcntl(fd,F_ADD_SEALS,F_SEAL_FUTURE_WRITE)==-1&&errno==EPERM);
 if(munmap(readonly,4096)||munmap(all,4096))return 205;
 int output=open("/output/seal-writes.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(output<0)return 206;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%u,%u,%u\n",sequence,slot,getpid(),getpgrp(),uid,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,checks,busy,errors);
 int failed=n<0||(size_t)n>=sizeof(row)||write(output,row,n)!=n;close(output);
 return failed||errors?207:0;
#undef CHECK
}
static int audit_seals(void)
{
 struct shared *control=map_shared(0);if(control==MAP_FAILED)return 208;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>SEAL_WINDOWS;
 if(munmap(control,16384))return 209;
 struct seal_window *all=stages();if(all==MAP_FAILED)return 210;
 for(unsigned i=0;i<SEAL_WINDOWS;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].future)!=expected;
  errors+=atomic_load(&all[i].dirty)!=expected;errors+=atomic_load(&all[i].unmapped)!=expected;errors+=atomic_load(&all[i].complete)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);
 if(munmap(all,4096))return 211;return errors?212:0;
}
#ifndef RT_SEAL_EXEC
#define RT_SEAL_EXEC __wrap_execv
#endif
int RT_SEAL_EXEC(const char *path,char *const argv[])
{
 if(getenv("RT_PAGE_READER")){int error=sealed();if(error)_exit(error);}
 return retained_cow_exec(path,argv);
}
#ifndef RT_SEAL_MAIN
#define RT_SEAL_MAIN __wrap_main
#endif
int RT_SEAL_MAIN(int argc,char **argv)
{return argc==2&&!strcmp(argv[1],"--seal-audit")?audit_seals():retained_cow_main(argc,argv);}
