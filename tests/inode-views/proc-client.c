// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <asm/unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "proc-control.h"
#include "runtime/link/include/object_selection.h"
static const char *names[] = {"fd","fdinfo","map_files","net","ns","cwd","task","comm"};
static void require(int ok,const char *message) {if (!ok) {perror(message);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *file=fopen("/proc/kallsyms","r");unsigned long long address;char kind,found[512];require(file!=NULL,"kallsyms");
 while (fscanf(file,"%llx %c %511s%*[^\n]\n",&address,&kind,found)==3)
  if (!strcmp(found,name)) {fclose(file);require(address!=0,"visible method");return address;}
 fclose(file);fprintf(stderr,"missing method %s\n",name);exit(1);
}
static void marker(const char *prefix,const char *suffix,int wait)
{
 char path[160];require(snprintf(path,sizeof(path),"%s.%s",prefix,suffix)<(int)sizeof(path),"marker path");
 if (wait) {unsigned i;for (i=0;i<300000&&access(path,F_OK);++i) usleep(1000);require(i<300000,"proc handshake");}
 else {FILE *file=fopen(path,"w");require(file!=NULL,"marker");require(fprintf(file,"%d\n",getpid())>0&&!fclose(file),"marker write");}
}
static void check(const char *stage,const char *kind,int fd,unsigned long long expected)
{
 struct stat before,after;require(!fstat(fd,&before),"proc stat");
 errno=0;long changed=syscall(__NR_fchmodat2,fd,"",0600,AT_EMPTY_PATH|AT_SYMLINK_NOFOLLOW);int chmod_error=errno;
 require(changed==-1&&chmod_error,"proc mode refusal");
 int observer=open("/dev/rt-proc-observe",O_RDWR|O_CLOEXEC);require(observer>=0,"proc observer");
 struct rt_proc_observation result={.descriptor=fd};require(!ioctl(observer,RT_PROC_OBSERVE,&result),"proc worker");close(observer);
 require(!fstat(fd,&after)&&before.st_mode==after.st_mode&&before.st_uid==after.st_uid&&before.st_gid==after.st_gid,"unchanged proc attributes");
 require(result.method==expected&&result.denied_calls==64&&result.empty_calls==64&&!result.errors&&!result.has_mm,"proc worker method and results");
 require(fcntl(fd,F_GETFD)&FD_CLOEXEC,"close-on-exec object");
 printf("%s,%s,%u,%u,%u,%llu,%llu,%llu,%d,%u,%u,%u,%d,%llu,%llu,%llu\n",stage,kind,(unsigned)after.st_mode,(unsigned)after.st_uid,(unsigned)after.st_gid,(unsigned long long)after.st_size,(unsigned long long)after.st_blocks,(unsigned long long)after.st_nlink,chmod_error,result.denied_calls,result.empty_calls,result.errors,result.has_mm,(unsigned long long)result.method,(unsigned long long)result.operations,(unsigned long long)result.inode);fflush(stdout);
}
static void global(const char *stage)
{
 int fd=open("/proc/1/ns",O_PATH|O_NOFOLLOW|O_CLOEXEC);require(fd>=0,"existing global namespace directory");
 check(stage,"global-ns",fd,symbol("proc_nochmod_setattr"));close(fd);
}
int main(int argc,char **argv)
{
 if (argc<2) return 2;
 if (!strcmp(argv[1],"wait")) {if (argc!=4) return 2;marker(argv[2],argv[3],1);return 0;}
 if (!strcmp(argv[1],"pinned")||!strcmp(argv[1],"unload")) {
  int pinned=!strcmp(argv[1],"pinned");for (unsigned i=0;i<(pinned?1:10000);++i) {
   errno=0;long result=syscall(SYS_delete_module,"rt_proc_versions",O_NONBLOCK);
   if (pinned) {require(result==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"proc inodes retain code");return 0;}
   if (!result) return 0;if (errno!=EBUSY&&errno!=EWOULDBLOCK) break;usleep(1000);
  }
  perror("proc code retirement");return 1;
 }
 puts("stage,kind,mode,uid,gid,size,blocks,nlink,chmod_errno,denied_calls,empty_calls,errors,has_mm,method,operations,inode");
 if (!strcmp(argv[1],"global")) {global("baseline");return 0;}
 if (argc!=5||strcmp(argv[1],"hold")) return 2;
 unsigned long long initial=symbol(argv[3]),after=symbol(argv[4]);int fds[8];
 for (unsigned i=0;i<8;++i) {
  char path[128];
  if (i==7) snprintf(path,sizeof(path),"/proc/self/task/%d/comm",getpid());
  else snprintf(path,sizeof(path),"/proc/self/%s",names[i]);
  fds[i]=open(path,O_PATH|O_NOFOLLOW|O_CLOEXEC);require(fds[i]>=0,"create proc inode");
 }
 global("initial");require(!rt_object_view_select("/manager.o",-1),"clear creator selection");
 for (unsigned i=0;i<8;++i) check("initial",names[i],fds[i],initial);
 const char *ready=getenv("RT_WORKLOAD_READY_FD");if (ready) {int fd=atoi(ready);long long pid=getpid();require(write(fd,&pid,sizeof(pid))==sizeof(pid),"proc ready");close(fd);}
 marker(argv[2],"ready",0);marker(argv[2],"release",1);
 global("after-unlink");for (unsigned i=0;i<8;++i) {check("after-unlink",names[i],fds[i],after);close(fds[i]);}
 marker(argv[2],"done",0);marker(argv[2],"finish",1);return 0;
}
