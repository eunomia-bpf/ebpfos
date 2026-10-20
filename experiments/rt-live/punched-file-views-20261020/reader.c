// SPDX-License-Identifier: GPL-2.0-only
#define RT_RESIZE_EXEC retained_resize_exec
#define RT_RESIZE_MAIN retained_resize_main
#include "../resized-file-views-20261020/reader.c"
#undef RT_RESIZE_EXEC
#undef RT_RESIZE_MAIN
#include <linux/falloc.h>
#include "state.h"
static int punch_fd(unsigned sequence)
{
 const char*text=getenv("RT_PUNCH_FDS");if(!text)return -1;
 for(unsigned i=0;i<=sequence;i++){
  char*end;errno=0;long fd=strtol(text,&end,10);
  if(errno||end==text||fd<0||fd>INT_MAX)return -1;
  if(i==sequence)return fd;if(*end!=',')return -1;text=end+1;
 }
 return -1;
}
static struct punch_window *punch_stages(void)
{
 int fd=open("/punch-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int punched(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 190;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=170)return 191;
 int fd=punch_fd(sequence);struct stat st;if(fd<0||fstat(fd,&st)||st.st_size!=12288)return 192;
 struct punch_window*all=punch_stages();if(all==MAP_FAILED)return 193;
 struct punch_window*w=all+sequence;
 uint64_t*shared=mmap(0,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint64_t*readonly=mmap(0,12288,PROT_READ,MAP_SHARED,fd,0);
 uint64_t*private=mmap(0,12288,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 194;
 shared[slot]=wanted(sequence,slot);shared[512+slot]=wanted(sequence,slot)+1000;shared[1024+slot]=wanted(sequence,slot)+3000;
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 195;
 private[512+slot]=UINT64_C(0xcafe0000)+slot;
 atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 196;
 unsigned checks=0,errors=0,partial=sequence%2;
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"punch seq %u slot %u %s errno %d\n",sequence,slot,label,errno);}}while(0)
 if(!slot){
  errno=0;CHECK("KEEP_SIZE required",fallocate(fd,FALLOC_FL_PUNCH_HOLE,4096,4096)==-1&&errno==EOPNOTSUPP);
  for(unsigned i=0;i<2;i++)CHECK("refused punch preserves bytes",shared[512+i]==wanted(sequence,i)+1000);
  CHECK("punch",fallocate(fd,FALLOC_FL_PUNCH_HOLE|FALLOC_FL_KEEP_SIZE,partial?4104:4096,partial?8:4096)==0);
  atomic_fetch_or(&w->punched,1);
 }else{if(wait_bits(&w->punched,1))return 197;atomic_fetch_or(&w->punched,2);}
 if(wait_bits(&w->punched,3))return 198;
 struct stat now;CHECK("size retained",fstat(fd,&now)==0&&now.st_size==12288);
 uint64_t middle[2]={0};CHECK("punched file",pread(fd,middle,sizeof(middle),4096)==sizeof(middle));
 for(unsigned i=0;i<2;i++){
  uint64_t expected=partial&&i==0?wanted(sequence,i)+1000:0;
  CHECK("shared punched bytes",shared[512+i]==expected);CHECK("readonly punched bytes",readonly[512+i]==expected);
  CHECK("file punched bytes",middle[i]==expected);
  CHECK("private COW retained",private[512+i]==(i==slot?UINT64_C(0xcafe0000)+slot:wanted(sequence,i)+1000));
  CHECK("shared first page",shared[i]==wanted(sequence,i));CHECK("readonly first page",readonly[i]==wanted(sequence,i));
  CHECK("private first page",private[i]==wanted(sequence,i));
  CHECK("shared last page",shared[1024+i]==wanted(sequence,i)+3000);CHECK("readonly last page",readonly[1024+i]==wanted(sequence,i)+3000);
  CHECK("private last page",private[1024+i]==wanted(sequence,i)+3000);
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 199;
 shared[512+slot]=wanted(sequence,slot)+5000;atomic_fetch_or(&w->dirty,1U<<slot);
 if(wait_bits(&w->dirty,3))return 200;
 CHECK("refilled file",pread(fd,middle,sizeof(middle),4096)==sizeof(middle));
 for(unsigned i=0;i<2;i++){
  CHECK("refilled shared bytes",shared[512+i]==wanted(sequence,i)+5000);
  CHECK("refilled readonly bytes",readonly[512+i]==wanted(sequence,i)+5000);
  CHECK("refilled file bytes",middle[i]==wanted(sequence,i)+5000);
  CHECK("private COW still retained",private[512+i]==(i==slot?UINT64_C(0xcafe0000)+slot:wanted(sequence,i)+1000));
 }
 if(munmap(shared,12288)||munmap(readonly,12288)||munmap(private,12288)||munmap(all,4096))return 201;
 int output=open("/output/punch-writes.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(output<0)return 202;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%u,%u,%u\n",sequence,slot,getpid(),getpgrp(),uid,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,partial,checks,errors);
 int failed=n<0||(size_t)n>=sizeof(row)||write(output,row,n)!=n;close(output);return failed||errors?203:0;
#undef CHECK
}
static int audit_punch(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 204;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 205;
 struct punch_window*all=punch_stages();if(all==MAP_FAILED)return 206;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].copied)!=expected;
  errors+=atomic_load(&all[i].punched)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].dirty)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);
 if(munmap(all,4096))return 207;return errors?208:0;
}
#ifndef RT_PUNCH_EXEC
#define RT_PUNCH_EXEC __wrap_execv
#endif
int RT_PUNCH_EXEC(const char*path,char*const argv[])
{if(getenv("RT_PAGE_READER")){int error=punched();if(error)_exit(error);}return retained_resize_exec(path,argv);}
#ifndef RT_PUNCH_MAIN
#define RT_PUNCH_MAIN __wrap_main
#endif
int RT_PUNCH_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--punch-audit")?audit_punch():retained_resize_main(argc,argv);}
