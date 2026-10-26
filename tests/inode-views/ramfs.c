// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "control.h"
#include "runtime/link/include/object_selection.h"
static int control;
static unsigned long long setter, getter;
static void require(int ok,const char *message)
{if(!ok){perror(message);exit(1);}}
static unsigned long long symbol(const char *name)
{
 FILE *file=fopen("/proc/kallsyms","r");unsigned long long address;char kind,found[512];
 require(file!=NULL,"kallsyms");
 while(fscanf(file,"%llx %c %511s%*[^\n]\n",&address,&kind,found)==3)
  if(!strcmp(found,name)){fclose(file);require(address!=0,"visible method");return address;}
 fclose(file);fprintf(stderr,"missing method %s\n",name);exit(1);
}
static unsigned long long check(const char *stage,int fd)
{
 unsigned char original[32],bytes[64];struct stat stat;
 for(unsigned i=0;i<sizeof(original);++i)original[i]=i+1;
 require(fchmod(fd,0640)==0 && ftruncate(fd,0)==0,"set mode and size");
 require(pwrite(fd,original,sizeof(original),0)==sizeof(original),"write file data");
 require(ftruncate(fd,4096)==0 && pwrite(fd,"Z",1,4095)==1,"extend file");
 memset(bytes,1,sizeof(bytes));require(pread(fd,bytes,sizeof(bytes),64)==sizeof(bytes),"read hole");
 for(unsigned i=0;i<sizeof(bytes);++i)require(bytes[i]==0,"zero hole");
 require(ftruncate(fd,17)==0 && pread(fd,bytes,1,17)==0 && ftruncate(fd,31)==0,"truncate and regrow");
 require(pread(fd,bytes,31,0)==31,"read regrown file");
 for(unsigned i=0;i<31;++i)require(bytes[i]==(i<17?original[i]:0),"preserved prefix and zero tail");
 require(fstat(fd,&stat)==0 && (stat.st_mode&07777)==0640 && stat.st_size==31,"inode stat");
 struct rt_regular_inode_observation result={.descriptor=fd};
 require(ioctl(control,RT_INODE_REGULAR,&result)==0,"regular inode worker");
 require(result.setattr_calls==64 && result.getattr_calls==64 && !result.errors && !result.has_mm &&
  result.setattr_method==setter && result.getattr_method==getter && result.size==(unsigned long long)stat.st_size &&
  result.mode==stat.st_mode && result.blocks==(unsigned long long)stat.st_blocks,"regular inode methods and state");
 printf("%s,%u,%llu,%llu,%llu,%u,%u,%u,%d,%llu,%llu,%llu\n",stage,(unsigned)stat.st_mode,
  (unsigned long long)stat.st_size,(unsigned long long)stat.st_blocks,(unsigned long long)stat.st_nlink,
  result.setattr_calls,result.getattr_calls,result.errors,result.has_mm,
  (unsigned long long)result.setattr_method,(unsigned long long)result.getattr_method,(unsigned long long)result.inode);
 fflush(stdout);return result.inode;
}
int main(int argc,char **argv)
{
 if(argc<2)return 2;
 if(!strcmp(argv[1],"mount")){
  require(!mkdir("/rtfs",0700)||errno==EEXIST,"mount directory");
  require(!mount("ramfs","/rtfs","ramfs",0,NULL),"mount ramfs");return 0;
 }
 if(!strcmp(argv[1],"umount")){require(!umount("/rtfs"),"unmount ramfs");return 0;}
 if(!strcmp(argv[1],"pinned")){
  errno=0;long rc=syscall(SYS_delete_module,"rt_ramfs_versions",O_NONBLOCK);
  require(rc==-1&&(errno==EBUSY||errno==EWOULDBLOCK),"cached inode retains source module");return 0;
 }
 if(!strcmp(argv[1],"unload")){
  for(unsigned i=0;i<10000;++i){if(!syscall(SYS_delete_module,"rt_ramfs_versions",O_NONBLOCK))return 0;if(errno!=EBUSY&&errno!=EWOULDBLOCK)break;usleep(1000);}
  perror("ramfs source module retirement");return 1;
 }
 if(argc<3)return 2;
 char path[128],hard[128],renamed[128],linkpath[128],relative[128];
 snprintf(path,sizeof(path),"/rtfs/%s",argv[2]);snprintf(hard,sizeof(hard),"/rtfs/%s.hard",argv[2]);
 snprintf(renamed,sizeof(renamed),"/rtfs/%s.renamed",argv[2]);snprintf(linkpath,sizeof(linkpath),"/rtfs/%s.sym",argv[2]);
 snprintf(relative,sizeof(relative),"%s.hard",argv[2]);
 if(!strcmp(argv[1],"remove")){
  require(!unlink(linkpath)&&!unlink(hard)&&!unlink(renamed),"remove all inode aliases");return 0;
 }
 if(argc!=5)return 2;
 control=open("/dev/rt-inode-observe",O_RDWR|O_CLOEXEC);require(control>=0,"inode observer");
 setter=symbol(argv[3]);getter=symbol(argv[4]);
 puts("stage,mode,size,blocks,nlink,setattr_calls,getattr_calls,errors,has_mm,setattr_method,getattr_method,inode");
 if(!strcmp(argv[1],"reopen")){
  int fd=open(hard,O_RDWR|O_CLOEXEC);require(fd>=0,"reopen cached hard link");
  unsigned long long inode=check("cached-hard-link",fd);close(fd);
  fd=open(renamed,O_RDWR|O_CLOEXEC);require(fd>=0,"reopen cached renamed file");
  require(check("cached-renamed",fd)==inode,"cached inode identity");close(fd);close(control);return 0;
 }
 if(strcmp(argv[1],"create"))return 2;
 int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);require(fd>=0,"create ramfs inode");
 unsigned long long inode=check("created",fd);
 require(!rt_object_view_select("/manager.o",-1),"clear creator selection");
 int duplicate=dup(fd);require(duplicate>=0,"duplicate file");close(fd);
 require(check("duplicate-after-clear",duplicate)==inode,"duplicated inode identity");
 require(!link(path,hard)&&!symlink(relative,linkpath)&&!rename(path,renamed),"link and rename inode");
 fd=open(hard,O_RDWR|O_CLOEXEC);require(fd>=0,"open hard link");require(check("hard-link",fd)==inode,"hard-link inode identity");close(fd);
 fd=open(linkpath,O_RDWR|O_CLOEXEC);require(fd>=0,"open symbolic link");require(check("symbolic-link",fd)==inode,"symlink target identity");close(fd);
 pid_t child=fork();require(child>=0,"fork");if(!child){check("inherited-descriptor",duplicate);_exit(0);}
 int status;require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),"child file operations");
 close(duplicate);fd=open(renamed,O_RDWR|O_CLOEXEC);require(fd>=0,"open renamed file");
 require(check("renamed",fd)==inode,"renamed inode identity");close(fd);close(control);return 0;
}
