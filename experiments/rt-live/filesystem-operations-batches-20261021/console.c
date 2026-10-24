// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <unistd.h>
static int same_filesystem(const struct statfs*a,const struct statfs*b)
{return a->f_type==b->f_type&&a->f_bsize==b->f_bsize&&a->f_namelen==b->f_namelen&&a->f_blocks==b->f_blocks&&a->f_files==b->f_files;}
#define FS_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"filesystem case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 const char*root="/output/rt-ramfs";if(mkdir(root,0700)||mount("rt-ramfs",root,"ramfs",MS_NOSUID|MS_NODEV,"mode=0700")){perror("ramfs setup");return 1;}
 puts("case,checks,errors,type,block_size,name_limit,blocks,files,size,hole_bytes,read_bytes");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;struct statfs before,opened,unlinked;FS_CHECK("query mounted filesystem",statfs(root,&before)==0);FS_CHECK("ramfs reports type block and name limits",(unsigned long)before.f_type==RAMFS_MAGIC&&before.f_bsize==4096&&before.f_namelen==255&&before.f_blocks==0&&before.f_files==0);
  char path[160],alias[160];snprintf(path,sizeof(path),"%s/file-%u",root,test);snprintf(alias,sizeof(alias),"%s/alias-%u",root,test);int fd=open(path,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC,0600);FS_CHECK("create private ramfs file",fd>=0);if(errors)return 2;
  uint64_t payload[8],target[8],zero[8]={0},marker=UINT64_C(0xfedcba9800000000)+test;for(unsigned i=0;i<8;i++)payload[i]=UINT64_C(0x1234567800000000)+8*test+i;
  FS_CHECK("write complete file payload",write(fd,payload,sizeof(payload))==sizeof(payload));FS_CHECK("write advances current offset",lseek(fd,0,SEEK_CUR)==64);FS_CHECK("seek to middle of payload",lseek(fd,16,SEEK_SET)==16);FS_CHECK("read middle words and advance offset",read(fd,target,16)==16&&!memcmp(target,payload+2,16)&&lseek(fd,0,SEEK_CUR)==32);
  FS_CHECK("positional write creates a sparse suffix",pwrite(fd,&marker,sizeof(marker),128)==sizeof(marker));FS_CHECK("positional write preserves current offset",lseek(fd,0,SEEK_CUR)==32);FS_CHECK("sparse hole reads as zero",pread(fd,target,sizeof(target),64)==sizeof(target)&&!memcmp(target,zero,sizeof(target)));
  errno=0;off_t bad=lseek(fd,-1,SEEK_SET);int seek_error=errno;FS_CHECK("negative seek refuses without changing offset",bad==-1&&seek_error==EINVAL&&lseek(fd,0,SEEK_CUR)==32);
  struct stat info,other;FS_CHECK("private file size and permissions are correct",fstat(fd,&info)==0&&info.st_size==136&&(info.st_mode&0777)==0600&&info.st_nlink==1);FS_CHECK("descriptor filesystem query matches pathname",fstatfs(fd,&opened)==0&&same_filesystem(&before,&opened));
  FS_CHECK("link second name to same inode",link(path,alias)==0&&stat(alias,&other)==0&&other.st_ino==info.st_ino);FS_CHECK("both names contribute links",fstat(fd,&info)==0&&info.st_nlink==2);FS_CHECK("unlink both names while descriptor lives",unlink(path)==0&&unlink(alias)==0&&fstat(fd,&info)==0&&info.st_nlink==0);
  FS_CHECK("held descriptor retains original data",pread(fd,target,sizeof(target),0)==sizeof(target)&&!memcmp(target,payload,sizeof(target)));uint64_t actual=0;FS_CHECK("held descriptor retains sparse suffix",pread(fd,&actual,sizeof(actual),128)==sizeof(actual)&&actual==marker);FS_CHECK("filesystem query survives unlink of file",statfs(root,&unlinked)==0&&same_filesystem(&before,&unlinked));FS_CHECK("close held descriptor",close(fd)==0);
  printf("%u,%u,%u,%ld,%ld,%ld,%llu,%llu,136,64,64\n",test,checks,errors,(long)before.f_type,(long)before.f_bsize,(long)before.f_namelen,(unsigned long long)before.f_blocks,(unsigned long long)before.f_files);if(errors)return 3;
 }
 return umount(root)||rmdir(root)?4:0;
}
