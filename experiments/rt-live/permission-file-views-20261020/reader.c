// SPDX-License-Identifier: GPL-2.0-only
#define RT_EXEC_EXEC retained_exec_exec
#define RT_EXEC_MAIN retained_exec_main
#include "../exec-file-views-20261020/reader.c"
#undef RT_EXEC_EXEC
#undef RT_EXEC_MAIN
#include "state.h"
static int permission_fd(unsigned sequence)
{
 const char*text=getenv("RT_PERMISSION_RO_FDS");if(!text)return -1;
 for(unsigned i=0;i<=sequence;i++){
  char*end;errno=0;long fd=strtol(text,&end,10);
  if(errno||end==text||fd<0||fd>INT_MAX)return -1;
  if(i==sequence)return fd;if(*end!=',')return -1;text=end+1;
 }
 return -1;
}
static struct permission_window*permission_stages(void)
{
 int fd=open("/permission-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
#define PERMISSION_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"permission seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int permission_views(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 225;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=170)return 226;
 int original=exec_fd(sequence),ro=permission_fd(sequence);if(original<0||ro<0)return 227;
 char path[80];snprintf(path,sizeof(path),"/proc/self/fd/%d",original);
 int rw=open(path,O_RDWR|O_CLOEXEC);if(rw<0)return 228;
 unsigned checks=0,errors=0;struct stat st={0};
 PERMISSION_CHECK("initial mode",fstat(rw,&st)==0&&(st.st_mode&0777)==0666);
 PERMISSION_CHECK("read-only descriptor",(fcntl(ro,F_GETFL)&O_ACCMODE)==O_RDONLY);
 struct permission_window*all=permission_stages();if(all==MAP_FAILED)return 229;
 struct permission_window*w=all+sequence;
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->revoked,3))return 230;
 PERMISSION_CHECK("mode removed",fstat(rw,&st)==0&&(st.st_mode&0777)==0000);
 errno=0;int fresh=open(path,O_RDWR|O_CLOEXEC),open_error=errno;
 PERMISSION_CHECK("fresh open denied",fresh==-1&&open_error==EACCES);if(fresh>=0)close(fresh);
 errno=0;void*forbidden=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,ro,0);int map_error=errno;
 PERMISSION_CHECK("shared writable mapping denied",forbidden==MAP_FAILED&&map_error==EACCES);
 if(forbidden!=MAP_FAILED)munmap(forbidden,4096);
 uint64_t*shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,rw,0);
 uint64_t*readonly=mmap(0,4096,PROT_READ,MAP_SHARED,ro,0);
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,ro,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 231;
 errno=0;int protect=mprotect(readonly,4096,PROT_READ|PROT_WRITE),protect_error=errno;
 PERMISSION_CHECK("shared protection increase denied",protect==-1&&protect_error==EACCES);
 pid_t child=fork();if(child<0)return 232;
 if(!child){signal(SIGSEGV,SIG_DFL);((volatile uint64_t*)readonly)[slot]=17;_exit(233);}
 int status=-1;PERMISSION_CHECK("read-only write fault",waitpid(child,&status,0)==child&&WIFSIGNALED(status)&&WTERMSIG(status)==SIGSEGV);
 uint64_t value=wanted(sequence,slot);errno=0;ssize_t wrote=pwrite(ro,&value,sizeof(value),slot*sizeof(value));int write_error=errno;
 PERMISSION_CHECK("read-only write denied",wrote==-1&&write_error==EBADF);
 shared[slot]=value+7000;atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 234;
 private[slot]=value+8000;
 uint64_t file[2]={0};PERMISSION_CHECK("retained file read",pread(ro,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  PERMISSION_CHECK("shared write retained",shared[i]==wanted(sequence,i)+7000);
  PERMISSION_CHECK("read-only alias retained",readonly[i]==wanted(sequence,i)+7000);
  PERMISSION_CHECK("file write retained",file[i]==wanted(sequence,i)+7000);
  PERMISSION_CHECK("private copy isolated",private[i]==wanted(sequence,i)+(i==slot?8000:7000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 235;
 shared[slot]=value+9000;atomic_fetch_or(&w->dirty,1U<<slot);if(wait_bits(&w->dirty,3))return 236;
 PERMISSION_CHECK("refill file read",pread(ro,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  PERMISSION_CHECK("shared refill retained",shared[i]==wanted(sequence,i)+9000);
  PERMISSION_CHECK("read-only refill retained",readonly[i]==wanted(sequence,i)+9000);
  PERMISSION_CHECK("file refill retained",file[i]==wanted(sequence,i)+9000);
  PERMISSION_CHECK("private refill isolated",private[i]==wanted(sequence,i)+(i==slot?8000:7000));
 }
 int log=open("/output/permission-clients.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0)return 237;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%d,%llu,%llu,%u,%u,%d,%d,%d,%d,%d\n",sequence,slot,getpid(),getpgrp(),uid,child,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,checks,errors,open_error,map_error,protect_error,write_error,WIFSIGNALED(status)?WTERMSIG(status):0);
 int bad=n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n;if(close(log))bad=1;
 if(munmap(shared,4096)||munmap(readonly,4096)||munmap(private,4096)||close(rw))return 238;
 /* The exec protocol reuses this file; finish every read before either writer proceeds. */
 atomic_fetch_or(&w->finished,1U<<slot);if(wait_bits(&w->finished,3))return 239;
 if(munmap(all,4096)||bad)return 240;return errors?241:0;
}
#undef PERMISSION_CHECK
static int audit_permission(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 242;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 243;
 struct permission_window*all=permission_stages();if(all==MAP_FAILED)return 244;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].revoked)!=expected;
  errors+=atomic_load(&all[i].copied)!=expected;errors+=atomic_load(&all[i].checked)!=expected;
  errors+=atomic_load(&all[i].dirty)!=expected;errors+=atomic_load(&all[i].finished)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,6,%d\n",count,errors);
 if(munmap(all,4096))return 245;return errors?246:0;
}
#ifndef RT_PERMISSION_EXEC
#define RT_PERMISSION_EXEC __wrap_execv
#endif
int RT_PERMISSION_EXEC(const char*path,char*const argv[])
{if(getenv("RT_PAGE_READER")){int error=permission_views();if(error)_exit(error);}return retained_exec_exec(path,argv);}
#ifndef RT_PERMISSION_MAIN
#define RT_PERMISSION_MAIN __wrap_main
#endif
int RT_PERMISSION_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--permission-audit")?audit_permission():retained_exec_main(argc,argv);}
