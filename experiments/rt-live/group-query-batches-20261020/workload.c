// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/fsuid.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
static const gid_t owners[]={501,511,0,512,601,603,604,9999};
static char directory[128];
static int path(char *buffer,size_t bytes,unsigned slot)
{return snprintf(buffer,bytes,"%s/%u",directory,slot)>=(int)bytes;}
static int child(unsigned group,unsigned root_group,const gid_t *groups,unsigned count)
{
 gid_t primary=501+10*group,effective=group?512:0;
 if(setresgid(primary,effective,513)||setresuid(2001+100*group,2001+100*group,2001+100*group))return 10;
 setfsgid(primary);if((gid_t)setfsgid((gid_t)-1)!=primary)return 11;
 gid_t actual[258];for(unsigned i=0;i<258;++i)actual[i]=(gid_t)-1;
 if(getgroups(258,actual)!=(int)count)return 12;
 for(unsigned i=0;i<count;++i)if(actual[i]!=groups[i])return 13;
 for(unsigned repeat=0;repeat<64;++repeat){
  for(unsigned i=0;i<sizeof(owners)/sizeof(owners[0]);++i){
   char name[160],value=0;if(path(name,sizeof(name),i))return 14;
   int wanted=owners[i]==primary||owners[i]==601||owners[i]==603||(root_group&&owners[i]==0);
   errno=0;int fd=open(name,O_RDONLY|O_CLOEXEC);
   if(!wanted){if(fd>=0){close(fd);return 15;}if(errno!=EACCES)return 16;continue;}
   if(fd<0)return 17;int ok=read(fd,&value,1)==1&&value=='A'+(int)i;close(fd);if(!ok)return 18;
  }
  char value[64]={0};int fd=open("/proc/sys/kernel/pid_max",O_RDONLY|O_CLOEXEC);
  if(fd<0)return 19;int bytes=read(fd,value,sizeof(value)-1);close(fd);
  if(bytes<=0||strtol(value,NULL,10)<=0)return 20;
 }
 return 0;
}
int main(void)
{
 umask(0);snprintf(directory,sizeof(directory),"/tmp/rt-group-query-%ld",(long)getpid());
 if(mkdir(directory,0755))return 1;
 for(unsigned i=0;i<sizeof(owners)/sizeof(owners[0]);++i){
  char name[160];if(path(name,sizeof(name),i))return 2;
  int fd=open(name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0440);char value='A'+i;
  if(fd<0||fchown(fd,0,owners[i])||write(fd,&value,1)!=1)return 3;close(fd);
 }
 for(unsigned root_group=0;root_group<2;++root_group){
  gid_t groups[258];unsigned count=0;
  if(root_group)groups[count++]=0;
  groups[count++]=601;groups[count++]=603;
  for(unsigned i=0;i<255;++i)groups[count++]=5001+2*i;
  if(setgroups(count,groups))return 4;
  pid_t children[2];
  for(unsigned group=0;group<2;++group){children[group]=fork();if(children[group]<0)return 5;if(!children[group])_exit(child(group,root_group,groups,count));}
  for(unsigned group=0;group<2;++group){int status=0;if(waitpid(children[group],&status,0)!=children[group]||!WIFEXITED(status)||WEXITSTATUS(status)){fprintf(stderr,"credential child %u/%u status=%d\n",root_group,group,status);return 6;}}
 }
 if(setgroups(0,NULL))return 7;
 for(unsigned i=0;i<sizeof(owners)/sizeof(owners[0]);++i){char name[160];if(path(name,sizeof(name),i)||unlink(name))return 8;}
 if(rmdir(directory))return 9;
 puts("2304 permission checks and 1030 inherited group values pass");return 0;
}
