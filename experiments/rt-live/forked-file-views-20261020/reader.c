// SPDX-License-Identifier: GPL-2.0-only
#define RT_PUNCH_EXEC retained_punch_exec
#define RT_PUNCH_MAIN retained_punch_main
#include "../punched-file-views-20261020/reader.c"
#undef RT_PUNCH_EXEC
#undef RT_PUNCH_MAIN
#include "state.h"
static int fork_fd(unsigned sequence)
{
 const char*text=getenv("RT_FORK_FDS");if(!text)return -1;
 for(unsigned i=0;i<=sequence;i++){
  char*end;errno=0;long fd=strtol(text,&end,10);
  if(errno||end==text||fd<0||fd>INT_MAX)return -1;
  if(i==sequence)return fd;if(*end!=',')return -1;text=end+1;
 }
 return -1;
}
static struct fork_window *fork_stages(void)
{
 int fd=open("/fork-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int fork_row(const char *name,unsigned sequence,unsigned slot,pid_t relative,
                    struct stat *st,unsigned checks,unsigned errors)
{
 char path[80];snprintf(path,sizeof(path),"/output/fork-%s.csv",name);
 int fd=open(path,O_WRONLY|O_APPEND|O_CLOEXEC);if(fd<0)return -1;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%d,%llu,%llu,%u,%u\n",sequence,slot,getpid(),getpgrp(),getuid(),relative,(unsigned long long)st->st_dev,(unsigned long long)st->st_ino,checks,errors);
 int failed=n<0||(size_t)n>=sizeof(row)||write(fd,row,n)!=n;if(close(fd))failed=1;return failed?-1:0;
}
static int forked(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 150;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=170)return 151;
 int fd=fork_fd(sequence);struct stat st;if(fd<0||fstat(fd,&st)||st.st_size!=4096)return 152;
 struct fork_window*all=fork_stages();if(all==MAP_FAILED)return 153;
 struct fork_window*w=all+sequence;
 uint64_t*shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint64_t*readonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 154;
 shared[slot]=wanted(sequence,slot);atomic_fetch_or(&w->ready,1U<<slot);
 if(wait_bits(&w->ready,3))return 155;
 private[slot]=wanted(sequence,slot)+1000;atomic_fetch_or(&w->copied,1U<<slot);
 if(wait_bits(&w->copied,3))return 156;
 pid_t child=fork();if(child<0)return 157;
 unsigned checks=0,errors=0;struct stat now;uint64_t file[2]={0};
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"fork seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
 if(!child){
  pid_t parent=getppid();
  uint64_t*newshared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
  uint64_t*newreadonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);
  if(newshared==MAP_FAILED||newreadonly==MAP_FAILED)_exit(158);
  private[slot]=wanted(sequence,slot)+2000;newshared[slot]=wanted(sequence,slot)+3000;
  atomic_fetch_or(&w->children,1U<<slot);if(wait_bits(&w->children,3))_exit(159);
  CHECK("child size",fstat(fd,&now)==0&&now.st_size==4096);
  CHECK("child file",pread(fd,file,sizeof(file),0)==sizeof(file));
  for(unsigned i=0;i<2;i++){
   uint64_t value=wanted(sequence,i)+3000;
   CHECK("inherited shared",shared[i]==value);CHECK("inherited readonly",readonly[i]==value);
   CHECK("new shared",newshared[i]==value);CHECK("new readonly",newreadonly[i]==value);
   CHECK("file shared",file[i]==value);
   CHECK("child private copy",private[i]==wanted(sequence,i)+(i==slot?2000:0));
  }
  if(fork_row("children",sequence,slot,parent,&st,checks,errors))_exit(160);
  if(munmap(newshared,4096)||munmap(newreadonly,4096)||munmap(shared,4096)||munmap(readonly,4096)||munmap(private,4096)||munmap(all,4096))_exit(161);
  _exit(errors?162:0);
 }
 int status=-1;CHECK("child drained",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 CHECK("parent size",fstat(fd,&now)==0&&now.st_size==4096);
 CHECK("parent file",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  uint64_t value=wanted(sequence,i)+3000;
  CHECK("parent shared",shared[i]==value);CHECK("parent readonly",readonly[i]==value);CHECK("parent file shared",file[i]==value);
  CHECK("parent private copy",private[i]==wanted(sequence,i)+(i==slot?1000:0));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 163;
 shared[slot]=wanted(sequence,slot)+5000;atomic_fetch_or(&w->dirty,1U<<slot);if(wait_bits(&w->dirty,3))return 164;
 CHECK("refilled file",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  uint64_t value=wanted(sequence,i)+5000;
  CHECK("refilled shared",shared[i]==value);CHECK("refilled readonly",readonly[i]==value);CHECK("refilled file value",file[i]==value);
  CHECK("parent private still retained",private[i]==wanted(sequence,i)+(i==slot?1000:0));
 }
 if(fork_row("parents",sequence,slot,child,&st,checks,errors))return 165;
 if(munmap(shared,4096)||munmap(readonly,4096)||munmap(private,4096)||munmap(all,4096))return 166;
 return errors?167:0;
#undef CHECK
}
static int audit_fork(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 168;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 169;
 struct fork_window*all=fork_stages();if(all==MAP_FAILED)return 170;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].copied)!=expected;
  errors+=atomic_load(&all[i].children)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].dirty)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,4,5,%d\n",count,errors);
 if(munmap(all,4096))return 171;return errors?172:0;
}
#ifndef RT_FORK_EXEC
#define RT_FORK_EXEC __wrap_execv
#endif
int RT_FORK_EXEC(const char*path,char*const argv[])
{if(getenv("RT_PAGE_READER")){int error=forked();if(error)_exit(error);}return retained_punch_exec(path,argv);}
#ifndef RT_FORK_MAIN
#define RT_FORK_MAIN __wrap_main
#endif
int RT_FORK_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--fork-audit")?audit_fork():retained_punch_main(argc,argv);}
