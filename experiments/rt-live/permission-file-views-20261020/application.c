// SPDX-License-Identifier: GPL-2.0-only
static int permission_prepare(int *,unsigned);
#define RT_EXEC_PREPARE permission_prepare
#define RT_EXEC_APPLICATION retained_exec_application
#include "../exec-file-views-20261020/application.c"
#undef RT_EXEC_APPLICATION
#undef RT_EXEC_PREPARE
#include "state.h"
#include <time.h>
#include <signal.h>
#include <sys/wait.h>
#include <sys/mman.h>
static pid_t permission_coordinator;
static int permission_ro[170];
static int permission_wait(_Atomic unsigned*word)
{
 struct timespec begin,t; if(clock_gettime(CLOCK_MONOTONIC,&begin))return -1;
 unsigned spins=0;
 while(atomic_load(word)!=3){if(!(++spins%1024)){
  if(clock_gettime(CLOCK_MONOTONIC,&t)||t.tv_sec-begin.tv_sec>10)return -1;
  }__asm__ volatile("pause":::"memory");}
 return 0;
}
static int permission_prepare(int*files,unsigned count)
{
 char text[2048];size_t at=0;
 for(unsigned i=0;i<count;i++){
  char path[80];snprintf(path,sizeof(path),"/proc/self/fd/%d",files[i]);
  if(fchmod(files[i],0666))return 210;
  permission_ro[i]=open(path,O_RDONLY);if(permission_ro[i]<0)return 211;
  int n=snprintf(text+at,sizeof(text)-at,"%s%d",i?",":"",permission_ro[i]);
  if(n<0||(size_t)n>=sizeof(text)-at)return 212;at+=n;
 }
 if(setenv("RT_PERMISSION_RO_FDS",text,1))return 213;
 permission_coordinator=fork();if(permission_coordinator<0)return 214;
 if(!permission_coordinator){
  int fd=open("/permission-stages",O_RDWR|O_CLOEXEC);if(fd<0)_exit(215);
  struct permission_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);
  if(all==MAP_FAILED)_exit(216);
  for(unsigned i=0;i<count;i++){
   if(permission_wait(&all[i].ready)||fchmod(files[i],0000))_exit(217);
   atomic_store(&all[i].revoked,3);
   if(permission_wait(&all[i].finished))_exit(218);
  }
  if(munmap(all,4096))_exit(219);_exit(0);
 }
 return 0;
}
int __wrap_main(int argc,char**argv)
{
 int result=retained_exec_application(argc,argv),status=-1;
 if(permission_coordinator>0){
  if(result)kill(permission_coordinator,SIGKILL);
  if(waitpid(permission_coordinator,&status,0)!=permission_coordinator||!WIFEXITED(status)||WEXITSTATUS(status))return result?result:220;
 }
 if(result)return result;
 unsigned count=1+5*strtoul(argv[1],0,10),errors=0;
 FILE*details=fopen("/output/permission-files.csv","w");if(!details)return 221;
 fputs("sequence,device,inode,mode,bytes,first0,first1,errors\n",details);
 for(unsigned i=0;i<count;i++){
  struct stat st={0};uint64_t words[2]={0};int bad=fstat(permission_ro[i],&st)||pread(permission_ro[i],words,sizeof(words),0)!=sizeof(words);
  bad|=(st.st_mode&0777)!=0000||st.st_size!=4096;
  for(unsigned slot=0;slot<2;slot++)bad|=words[slot]!=UINT64_C(100000)*(i+1)+slot+5000;
  fprintf(details,"%u,%llu,%llu,%u,%lld,%llu,%llu,%d\n",i,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,st.st_mode&0777,(long long)st.st_size,(unsigned long long)words[0],(unsigned long long)words[1],bad);
  errors+=bad;if(close(permission_ro[i]))errors++;
 }
 if(fclose(details))errors++;
 FILE*summary=fopen("/output/permission-file-audit.csv","w");if(!summary)return 222;
 fprintf(summary,"windows,mode,bytes,coordinator_status,errors\n%u,0,4096,%d,%u\n",count,status,errors);
 if(fclose(summary))return 223;return errors?224:0;
}
