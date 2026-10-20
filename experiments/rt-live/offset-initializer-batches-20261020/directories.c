// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mount.h>
#include <sys/stat.h>
#include <dirent.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
static int create(int fd,const char*name,unsigned value)
{int f=openat(fd,name,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);if(f<0)return -1;uint64_t data=value;return write(f,&data,sizeof(data))==sizeof(data)&&close(f)==0?0:-1;}
static int scan(DIR*d,unsigned*seen,unsigned*newseen,unsigned*moved)
{
 *seen=*newseen=*moved=0;errno=0;struct dirent*e;
 while((e=readdir(d))){
  if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
  unsigned index=0;char end=0;
  if(sscanf(e->d_name,"f%u%c",&index,&end)==1&&index<12){if(*seen&(1U<<index))return -1;*seen|=1U<<index;}
  else if(sscanf(e->d_name,"n%u%c",&index,&end)==1&&index<4){if(*newseen&(1U<<index))return -1;*newseen|=1U<<index;}
  else if(!strcmp(e->d_name,"moved")){if((*moved)++)return -1;}
  else return -1;
 }
 return errno?-1:0;
}
int main(void)
{
 if(mkdir("/offset-root",0700)&&errno!=EEXIST)return 10;
 if(mount("tmpfs","/offset-root","tmpfs",0,"size=8m")){perror("mount tmpfs");return 11;}
 puts("case,initial_entries,cookie_resume,deleted_holes,new_entries,rename_inode,unlinked_open_directory");
 for(unsigned round=0;round<64;round++){
  char path[128];snprintf(path,sizeof(path),"/offset-root/d-%03u",round);if(mkdir(path,0700))return 12;
  DIR*d=opendir(path);if(!d)return 13;int fd=dirfd(d);
  for(unsigned i=0;i<12;i++){char name[16];snprintf(name,sizeof(name),"f%02u",i);if(create(fd,name,100*round+i))return 14;}
  unsigned order[12],used=0,initial=0;long cookie=0;struct dirent*e;
  while((e=readdir(d))){
   if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
   unsigned n=0;char end=0;if(used>=12||sscanf(e->d_name,"f%u%c",&n,&end)!=1||n>=12)return 15;
   if(initial&(1U<<n))return 15;initial|=1U<<n;order[used++]=n;if(used==6){cookie=telldir(d);if(cookie<0)return 16;}
  }
  if(used!=12||initial!=4095)return 17;
  seekdir(d,cookie);unsigned seen=0,fresh=0,moved=0,wanted=0;
  for(unsigned i=6;i<12;i++)wanted|=1U<<order[i];
  if(scan(d,&seen,&fresh,&moved)||seen!=wanted||fresh||moved)return 18;
  for(unsigned i=0;i<12;i+=2){char name[16];snprintf(name,sizeof(name),"f%02u",i);if(unlinkat(fd,name,0))return 19;}
  for(unsigned i=0;i<4;i++){char name[16];snprintf(name,sizeof(name),"n%02u",i);if(create(fd,name,9000+i))return 20;}
  seekdir(d,cookie);if(scan(d,&seen,&fresh,&moved)||seen!=(wanted&0xaaa)||fresh||moved)return 21;
  struct stat before={0},after={0};if(fstatat(fd,"f01",&before,0)||renameat(fd,"f01",fd,"moved")||fstatat(fd,"moved",&after,0)||before.st_ino!=after.st_ino||before.st_dev!=after.st_dev)return 22;
  rewinddir(d);if(scan(d,&seen,&fresh,&moved)||seen!=(0xaaa&~2U)||fresh!=15||moved!=1)return 23;
  for(unsigned i=3;i<12;i+=2){char name[16];snprintf(name,sizeof(name),"f%02u",i);if(unlinkat(fd,name,0))return 24;}
  for(unsigned i=0;i<4;i++){char name[16];snprintf(name,sizeof(name),"n%02u",i);if(unlinkat(fd,name,0))return 25;}
  if(unlinkat(fd,"moved",0)||rmdir(path)||fstat(fd,&after)||after.st_nlink||closedir(d))return 26;
  printf("%u,12,1,6,4,1,1\n",round);
 }
 if(umount("/offset-root")||rmdir("/offset-root"))return 27;
 return 0;
}
