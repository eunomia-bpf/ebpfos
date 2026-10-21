// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 puts("case,checks,errors,duplicated_words,moved_words,hole_words,file_offset,file_size");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;int source[2]={-1,-1},copy[2]={-1,-1},available=-1;
  CHECK("create source",pipe2(source,O_CLOEXEC|O_NONBLOCK)==0);CHECK("create copy",pipe2(copy,O_CLOEXEC|O_NONBLOCK)==0);if(source[0]<0||copy[0]<0)return 1;
  int file=memfd_create("pipe-buffers",MFD_CLOEXEC);CHECK("create memory file",file>=0);if(file<0)return 1;
  CHECK("size memory file",ftruncate(file,12288)==0);CHECK("set independent file offset",lseek(file,97,SEEK_SET)==97);
  uint64_t words[8],got[8]={0};for(unsigned i=0;i<8;i++)words[i]=100000*(test+1)+i;
  CHECK("write original words",write(source[1],words,sizeof(words))==sizeof(words));CHECK("duplicate pipe buffers",tee(source[0],copy[1],sizeof(words),SPLICE_F_NONBLOCK)==sizeof(words));
  CHECK("original bytes survive tee",ioctl(source[0],FIONREAD,&available)==0&&available==sizeof(words));CHECK("consume duplicate",read(copy[0],got,sizeof(got))==sizeof(got));for(unsigned i=0;i<8;i++)CHECK("duplicate word order",got[i]==words[i]);
  off_t position=8192;CHECK("move anonymous pipe data to file",splice(source[0],0,file,&position,sizeof(words),SPLICE_F_MOVE|SPLICE_F_NONBLOCK)==sizeof(words)&&position==8192+sizeof(words));
  CHECK("source drains after move",ioctl(source[0],FIONREAD,&available)==0&&available==0);CHECK("file data matches moved bytes",pread(file,got,sizeof(got),8192)==sizeof(got)&&!memcmp(got,words,sizeof(got)));
  position=8192;CHECK("move file data back to pipe",splice(file,&position,source[1],0,sizeof(words),SPLICE_F_MOVE|SPLICE_F_NONBLOCK)==sizeof(words)&&position==8192+sizeof(words));CHECK("consume restored words",read(source[0],got,sizeof(got))==sizeof(got));for(unsigned i=0;i<8;i++)CHECK("restored word order",got[i]==words[i]);
  position=0;CHECK("splice sparse zero page",splice(file,&position,source[1],0,sizeof(words),SPLICE_F_MOVE|SPLICE_F_NONBLOCK)==sizeof(words)&&position==sizeof(words));CHECK("duplicate sparse zero pipe buffers",tee(source[0],copy[1],sizeof(words),SPLICE_F_NONBLOCK)==sizeof(words));
  CHECK("read original zero words",read(source[0],got,sizeof(got))==sizeof(got));for(unsigned i=0;i<8;i++)CHECK("original hole reads zero",got[i]==0);
  CHECK("read duplicated zero words",read(copy[0],got,sizeof(got))==sizeof(got));for(unsigned i=0;i<8;i++)CHECK("duplicated hole reads zero",got[i]==0);
  CHECK("original is empty",ioctl(source[0],FIONREAD,&available)==0&&available==0);CHECK("copy is empty",ioctl(copy[0],FIONREAD,&available)==0&&available==0);
  struct stat info;CHECK("file offset and size survive explicit moves",fstat(file,&info)==0&&info.st_size==12288&&lseek(file,0,SEEK_CUR)==97);
  CHECK("close all five descriptors",close(source[0])==0&&close(source[1])==0&&close(copy[0])==0&&close(copy[1])==0&&close(file)==0);
  printf("%u,%u,%u,8,8,16,97,12288\n",test,checks,errors);if(errors)return 1;
 }
 return 0;
}
