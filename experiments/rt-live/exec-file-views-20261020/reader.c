// SPDX-License-Identifier: GPL-2.0-only
#define RT_FORK_EXEC retained_fork_exec
#define RT_FORK_MAIN retained_fork_main
#include "../forked-file-views-20261020/reader.c"
#undef RT_FORK_EXEC
#undef RT_FORK_MAIN
#include "state.h"
static int exec_fd(unsigned sequence)
{
 const char*text=getenv("RT_EXEC_FDS");if(!text)return -1;
 for(unsigned i=0;i<=sequence;i++){
  char*end;errno=0;long fd=strtol(text,&end,10);
  if(errno||end==text||fd<0||fd>INT_MAX)return -1;
  if(i==sequence)return fd;if(*end!=',')return -1;text=end+1;
 }
 return -1;
}
static struct exec_window *exec_stages(void)
{
 int fd=open("/exec-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int exec_mappings(void)
{
 FILE *file=fopen("/proc/self/maps","r");if(!file)return -1;
 char line[1024];int count=0;while(fgets(line,sizeof(line),file))count+=strstr(line,"memfd:rt-shared-exec")!=NULL;
 int failed=ferror(file);if(fclose(file))failed=1;return failed?-1:count;
}
static int exec_row(const char*name,unsigned sequence,unsigned slot,pid_t relative,
                    struct stat *st,unsigned checks,unsigned errors,int oldmaps,int newmaps,int closed)
{
 char path[80];snprintf(path,sizeof(path),"/output/exec-%s.csv",name);
 int fd=open(path,O_WRONLY|O_APPEND|O_CLOEXEC);if(fd<0)return -1;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%d,%llu,%llu,%u,%u,%d,%d,%d\n",sequence,slot,getpid(),getpgrp(),getuid(),relative,(unsigned long long)st->st_dev,(unsigned long long)st->st_ino,checks,errors,oldmaps,newmaps,closed);
 int failed=n<0||(size_t)n>=sizeof(row)||write(fd,row,n)!=n;if(close(fd))failed=1;return failed?-1:0;
}
#define EXEC_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"exec seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int exec_writer(char**argv)
{
 unsigned sequence=strtoul(argv[2],0,10),slot=strtoul(argv[3],0,10);
 int fd=strtol(argv[4],0,10),closed=strtol(argv[5],0,10);if(sequence>=170||slot>=2||fd<0||closed<0)return 120;
 unsigned checks=0,errors=0;struct stat st={0};
 int flags=fcntl(fd,F_GETFD);EXEC_CHECK("inherited descriptor",flags>=0&&!(flags&FD_CLOEXEC));
 errno=0;int closed_result=fcntl(closed,F_GETFD),closed_error=errno;
 EXEC_CHECK("close on exec",closed_result==-1&&closed_error==EBADF);
 int oldmaps=exec_mappings();EXEC_CHECK("old mappings removed",oldmaps==0);
 EXEC_CHECK("file size",fstat(fd,&st)==0&&st.st_size==4096);
 struct exec_window*all=exec_stages();if(all==MAP_FAILED)return 121;
 struct exec_window*w=all+sequence;
 uint64_t*shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint64_t*readonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 122;
 int newmaps=exec_mappings();EXEC_CHECK("new mappings only",newmaps==3);
 for(unsigned i=0;i<2;i++)EXEC_CHECK("fresh private bytes",private[i]==wanted(sequence,i));
 private[slot]=wanted(sequence,slot)+2000;
 atomic_fetch_or(&w->executed,1U<<slot);if(wait_bits(&w->executed,3))return 123;
 shared[slot]=wanted(sequence,slot)+3000;
 atomic_fetch_or(&w->children,1U<<slot);if(wait_bits(&w->children,3))return 124;
 uint64_t file[2]={0};EXEC_CHECK("shared file",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  EXEC_CHECK("shared bytes",shared[i]==wanted(sequence,i)+3000);
  EXEC_CHECK("readonly bytes",readonly[i]==wanted(sequence,i)+3000);
  EXEC_CHECK("file bytes",file[i]==wanted(sequence,i)+3000);
  EXEC_CHECK("private bytes",private[i]==wanted(sequence,i)+(i==slot?2000:0));
 }
 if(exec_row("children",sequence,slot,getppid(),&st,checks,errors,oldmaps,newmaps,closed_error))return 125;
 if(munmap(shared,4096)||munmap(readonly,4096)||munmap(private,4096)||munmap(all,4096))return 126;
 return errors?127:0;
}
static int exec_views(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 128;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=170)return 129;
 int fd=exec_fd(sequence);struct stat st;if(fd<0||fstat(fd,&st)||st.st_size!=4096)return 130;
 struct exec_window*all=exec_stages();if(all==MAP_FAILED)return 131;
 struct exec_window*w=all+sequence;
 uint64_t*shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint64_t*readonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 132;
 shared[slot]=wanted(sequence,slot);atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 133;
 private[slot]=wanted(sequence,slot)+1000;atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 134;
 pid_t child=fork();if(child<0)return 135;
 if(!child){
  private[slot]=wanted(sequence,slot)+9000;
  int closefd=fcntl(fd,F_DUPFD_CLOEXEC,900);if(closefd<0)_exit(136);
  char seq_text[16],slot_text[16],fd_text[16],close_text[16];
  snprintf(seq_text,sizeof(seq_text),"%u",sequence);snprintf(slot_text,sizeof(slot_text),"%u",slot);
  snprintf(fd_text,sizeof(fd_text),"%d",fd);snprintf(close_text,sizeof(close_text),"%d",closefd);
  execl("/shared-test","shared-test","--exec-writer",seq_text,slot_text,fd_text,close_text,(char*)0);_exit(137);
 }
 unsigned checks=0,errors=0;struct stat now;uint64_t file[2]={0};int status=-1;
 EXEC_CHECK("exec child drained",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 EXEC_CHECK("parent size",fstat(fd,&now)==0&&now.st_size==4096);
 EXEC_CHECK("parent file",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  EXEC_CHECK("parent shared",shared[i]==wanted(sequence,i)+3000);
  EXEC_CHECK("parent readonly",readonly[i]==wanted(sequence,i)+3000);
  EXEC_CHECK("parent file shared",file[i]==wanted(sequence,i)+3000);
  EXEC_CHECK("parent private retained",private[i]==wanted(sequence,i)+(i==slot?1000:0));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 138;
 shared[slot]=wanted(sequence,slot)+5000;atomic_fetch_or(&w->dirty,1U<<slot);if(wait_bits(&w->dirty,3))return 139;
 EXEC_CHECK("refilled file",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  EXEC_CHECK("refilled shared",shared[i]==wanted(sequence,i)+5000);
  EXEC_CHECK("refilled readonly",readonly[i]==wanted(sequence,i)+5000);
  EXEC_CHECK("refilled file value",file[i]==wanted(sequence,i)+5000);
  EXEC_CHECK("parent private still retained",private[i]==wanted(sequence,i)+(i==slot?1000:0));
 }
 if(exec_row("parents",sequence,slot,child,&st,checks,errors,-1,-1,-1))return 140;
 if(munmap(shared,4096)||munmap(readonly,4096)||munmap(private,4096)||munmap(all,4096))return 141;
 return errors?142:0;
}
#undef EXEC_CHECK
static int audit_exec(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 143;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 144;
 struct exec_window*all=exec_stages();if(all==MAP_FAILED)return 145;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].copied)!=expected;
  errors+=atomic_load(&all[i].executed)!=expected;errors+=atomic_load(&all[i].children)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].dirty)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,4,6,%d\n",count,errors);
 if(munmap(all,4096))return 146;return errors?147:0;
}
#ifndef RT_EXEC_EXEC
#define RT_EXEC_EXEC __wrap_execv
#endif
int RT_EXEC_EXEC(const char*path,char*const argv[])
{if(getenv("RT_PAGE_READER")){int error=exec_views();if(error)_exit(error);}return retained_fork_exec(path,argv);}
#ifndef RT_EXEC_MAIN
#define RT_EXEC_MAIN __wrap_main
#endif
int RT_EXEC_MAIN(int argc,char**argv)
{if(argc==6&&!strcmp(argv[1],"--exec-writer"))return exec_writer(argv);return argc==2&&!strcmp(argv[1],"--exec-audit")?audit_exec():retained_fork_main(argc,argv);}
