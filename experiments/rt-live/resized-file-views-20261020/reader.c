// SPDX-License-Identifier: GPL-2.0-only
#define RT_SEAL_EXEC retained_seal_exec
#define RT_SEAL_MAIN retained_seal_main
#include "../sealed-file-views-20261020/reader.c"
#undef RT_SEAL_EXEC
#undef RT_SEAL_MAIN
#include <signal.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include "state.h"
static int resize_fd(unsigned sequence)
{
 const char*text=getenv("RT_RESIZE_FDS");if(!text)return -1;
 for(unsigned i=0;i<=sequence;i++){
  char*end;errno=0;long fd=strtol(text,&end,10);
  if(errno||end==text||fd<0||fd>INT_MAX)return -1;
  if(i==sequence)return fd;if(*end!=',')return -1;text=end+1;
 }
 return -1;
}
static struct resize_window *resize_stages(void)
{
 int fd=open("/resize-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int bus_fault(volatile uint64_t *mapping)
{
 pid_t child=fork();if(child<0)return 0;
 if(!child){
  struct rlimit limit={0};if(setrlimit(RLIMIT_CORE,&limit))_exit(73);
  uint64_t value=mapping[512];_exit(value?71:72);
 }
 int status;pid_t ended;do{ended=waitpid(child,&status,0);}while(ended<0&&errno==EINTR);
 return ended==child&&WIFSIGNALED(status)&&WTERMSIG(status)==SIGBUS;
}
static int resized(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 230;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=170)return 231;
 int fd=resize_fd(sequence);struct stat st;if(fd<0||fstat(fd,&st)||st.st_size!=8192)return 232;
 struct resize_window*all=resize_stages();if(all==MAP_FAILED)return 233;
 struct resize_window*w=all+sequence;
 uint64_t*shared=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint64_t*readonly=mmap(0,8192,PROT_READ,MAP_SHARED,fd,0);
 uint64_t*private=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 234;
 shared[slot]=wanted(sequence,slot);shared[512+slot]=wanted(sequence,slot)+1000;
 private[512+slot]=UINT64_C(0xfeed0000)+slot;
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 235;
 unsigned checks=0,errors=0;
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"resize seq %u slot %u %s errno %d\n",sequence,slot,label,errno);}}while(0)
 if(!slot){CHECK("shrink",ftruncate(fd,4096)==0);atomic_fetch_or(&w->shrunk,1);}
 else{if(wait_bits(&w->shrunk,1))return 236;atomic_fetch_or(&w->shrunk,2);}
 if(wait_bits(&w->shrunk,3))return 237;
 struct stat now;CHECK("shrunk size",fstat(fd,&now)==0&&now.st_size==4096);
 for(unsigned i=0;i<2;i++){
  CHECK("retained first page",shared[i]==wanted(sequence,i));
  CHECK("readonly first page",readonly[i]==wanted(sequence,i));
 }
 CHECK("shared tail SIGBUS",bus_fault(shared));CHECK("readonly tail SIGBUS",bus_fault(readonly));CHECK("private tail SIGBUS",bus_fault(private));
 uint64_t tail[2]={1,1};CHECK("tail EOF",pread(fd,tail,sizeof(tail),4096)==0);
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 238;
 if(!slot){CHECK("grow",ftruncate(fd,8192)==0);atomic_fetch_or(&w->grown,1);}
 else{if(wait_bits(&w->grown,1))return 239;atomic_fetch_or(&w->grown,2);}
 if(wait_bits(&w->grown,3))return 240;
 CHECK("restored size",fstat(fd,&now)==0&&now.st_size==8192);
 CHECK("restored file",pread(fd,tail,sizeof(tail),4096)==sizeof(tail));
 for(unsigned i=0;i<2;i++){
  CHECK("new shared tail zero",shared[512+i]==0);CHECK("new readonly tail zero",readonly[512+i]==0);
  CHECK("old private tail discarded",private[512+i]==0);CHECK("new file tail zero",tail[i]==0);
 }
 // Both groups must observe the empty new page before either writes it.
 // The ready bits are reused only after the earlier all-ready barrier drained.
 atomic_fetch_and(&w->ready,~(1U<<slot));if(wait_bits(&w->ready,0))return 241;
 shared[512+slot]=wanted(sequence,slot)+2000;atomic_fetch_or(&w->dirty,1U<<slot);
 if(wait_bits(&w->dirty,3))return 242;
 CHECK("rewritten file",pread(fd,tail,sizeof(tail),4096)==sizeof(tail));
 for(unsigned i=0;i<2;i++){
  CHECK("rewritten shared tail",shared[512+i]==wanted(sequence,i)+2000);
  CHECK("rewritten readonly tail",readonly[512+i]==wanted(sequence,i)+2000);
  CHECK("rewritten file tail",tail[i]==wanted(sequence,i)+2000);
 }
 if(munmap(shared,8192)||munmap(readonly,8192)||munmap(private,8192)||munmap(all,4096))return 243;
 int output=open("/output/resize-writes.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(output<0)return 244;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%u,3,%u\n",sequence,slot,getpid(),getpgrp(),uid,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,checks,errors);
 int failed=n<0||(size_t)n>=sizeof(row)||write(output,row,n)!=n;close(output);return failed||errors?245:0;
#undef CHECK
}
static int audit_resize(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 246;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 247;
 struct resize_window*all=resize_stages();if(all==MAP_FAILED)return 248;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=0;errors+=atomic_load(&all[i].shrunk)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].grown)!=expected;errors+=atomic_load(&all[i].dirty)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);
 if(munmap(all,4096))return 249;return errors?250:0;
}
#ifndef RT_RESIZE_EXEC
#define RT_RESIZE_EXEC __wrap_execv
#endif
int RT_RESIZE_EXEC(const char*path,char*const argv[])
{if(getenv("RT_PAGE_READER")){int error=resized();if(error)_exit(error);}return retained_seal_exec(path,argv);}
#ifndef RT_RESIZE_MAIN
#define RT_RESIZE_MAIN __wrap_main
#endif
int RT_RESIZE_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--resize-audit")?audit_resize():retained_seal_main(argc,argv);}
