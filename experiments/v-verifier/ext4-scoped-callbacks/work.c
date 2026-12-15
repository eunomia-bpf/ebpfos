// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/ioctl.h>
#define EXT4_IOC_CLEAR_ES_CACHE _IO('f', 40)
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <err.h>
#include <string.h>
#include <stdlib.h>
int main(void)
{
 char path[]="/mnt/verified-XXXXXX";
 int fd=mkstemp(path); if(fd<0)err(1,"create");
 char b[4096],v[4096];
 memset(b,1,sizeof b);
 for(int i=0;i<32;i++){
   off_t pos=i*16384;
   if(pwrite(fd,b,sizeof b,pos+8192)!=sizeof b)err(1,"sparse write");
   if(ioctl(fd,EXT4_IOC_CLEAR_ES_CACHE)<0)err(1,"extent cache");
   if(lseek(fd,pos,SEEK_DATA)!=pos+8192 || lseek(fd,pos+8192,SEEK_HOLE)!=pos+12288) errx(1,"delayed extent");
   if(pread(fd,v,sizeof v,pos)!=sizeof v || memcmp(v,(char[4096]){},sizeof v))errx(1,"sparse read");
 }
 if(fsync(fd)||ftruncate(fd,0))err(1,"truncate");
 puts("32 delayed data and hole lookups matched");
 for(int i=0;i<32;i++) {
   memset(b,i+1,sizeof b);
   if(pwrite(fd,b,sizeof b,i*8192)!=sizeof b || fsync(fd))err(1,"write");
 }
 for(int i=0;i<32;i++) {
   memset(b,i+1,sizeof b);
   if(pread(fd,v,sizeof v,i*8192)!=sizeof v || memcmp(v,b,sizeof b))errx(1,"wrong data");
   if(i<31 && (pread(fd,v,sizeof v,i*8192+4096)!=sizeof v || memcmp(v,(char[4096]){},sizeof v)))errx(1,"wrong hole");
 }
 struct stat st;
 if(fstat(fd,&st)||st.st_size!=258048)errx(1,"wrong length");
 if(close(fd) || unlink(path))err(1,"cleanup");
 puts("32 written blocks and 31 holes matched");
}
