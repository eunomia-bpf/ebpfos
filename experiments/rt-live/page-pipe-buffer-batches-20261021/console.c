// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"pipe-buffer case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
static int private_file(const char *kind,unsigned index){char path[96];snprintf(path,sizeof(path),"/tmp/rt-pipe-%s-%u",kind,index);int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);if(fd>=0&&unlink(path)){close(fd);return -1;}return fd;}
static int fill_is(const unsigned char *p,unsigned size,unsigned char value){unsigned char different=0;for(unsigned j=0;j<size;j++)different|=p[j]^value;return !different;}
int main(void){
 puts("case,checks,errors,input_bytes,input_offset,input_position,output_bytes,tail_bytes,duplicate_suffix,zero_bytes,empty_errno");
 for(unsigned index=0;index<64;index++){
  unsigned checks=0;unsigned char data[12288],guard[12320],actual[12320];for(unsigned j=0;j<sizeof(data);j++)data[j]=1+(j*17+index*7)%251;
  int source=private_file("source",index),output=private_file("output",index),tail=private_file("tail",index);CHECK(source>=0&&output>=0&&tail>=0);CHECK(write(source,data,sizeof(data))==sizeof(data));CHECK(lseek(source,17,SEEK_SET)==17);CHECK(lseek(output,37,SEEK_SET)==37);CHECK(lseek(tail,13,SEEK_SET)==13);
  int p[2],q[2];CHECK(pipe2(p,O_NONBLOCK|O_CLOEXEC)==0);CHECK(pipe2(q,O_NONBLOCK|O_CLOEXEC)==0);
  off_t in_offset=0,out_offset=17;CHECK(splice(source,&in_offset,p[1],NULL,8192,SPLICE_F_NONBLOCK)==8192);CHECK(in_offset==8192&&lseek(source,0,SEEK_CUR)==17);
  CHECK(tee(p[0],q[1],8192,SPLICE_F_NONBLOCK)==8192);memset(guard,0xa5,sizeof(guard));CHECK(read(q[0],guard+16,17)==17);CHECK(!memcmp(guard+16,data,17));CHECK(fill_is(guard,16,0xa5)&&fill_is(guard+33,sizeof(guard)-33,0xa5));
  CHECK(splice(p[0],NULL,output,&out_offset,4099,SPLICE_F_NONBLOCK)==4099);CHECK(out_offset==4116&&lseek(output,0,SEEK_CUR)==37);
  memset(actual,0xa5,sizeof(actual));CHECK(pread(output,actual,4116,0)==4116);CHECK(fill_is(actual,17,0)&&!memcmp(actual+17,data,4099)&&fill_is(actual+4116,sizeof(actual)-4116,0xa5));
  CHECK(splice(q[0],NULL,tail,NULL,8175,SPLICE_F_NONBLOCK)==8175);CHECK(lseek(tail,0,SEEK_CUR)==8188);memset(actual,0xa5,sizeof(actual));CHECK(pread(tail,actual,8188,0)==8188);CHECK(fill_is(actual,13,0)&&!memcmp(actual+13,data+17,8175)&&fill_is(actual+8188,sizeof(actual)-8188,0xa5));
  errno=0;CHECK(read(q[0],guard,1)==-1&&errno==EAGAIN);int empty=errno;
  CHECK(tee(p[0],q[1],4093,SPLICE_F_NONBLOCK)==4093);CHECK(close(p[1])==0);memset(guard,0xa5,sizeof(guard));CHECK(read(p[0],guard+16,4093)==4093);CHECK(!memcmp(guard+16,data+4099,4093)&&fill_is(guard,16,0xa5)&&fill_is(guard+4109,sizeof(guard)-4109,0xa5));CHECK(read(p[0],guard,1)==0);
  CHECK(close(q[1])==0);memset(guard,0xa5,sizeof(guard));CHECK(read(q[0],guard+16,4093)==4093);CHECK(!memcmp(guard+16,data+4099,4093)&&fill_is(guard,16,0xa5)&&fill_is(guard+4109,sizeof(guard)-4109,0xa5));CHECK(read(q[0],guard,1)==0);CHECK(close(p[0])==0&&close(q[0])==0);
  int zero=open("/dev/zero",O_RDONLY|O_CLOEXEC);CHECK(zero>=0);CHECK(pipe2(p,O_NONBLOCK|O_CLOEXEC)==0&&pipe2(q,O_NONBLOCK|O_CLOEXEC)==0);CHECK(splice(zero,NULL,p[1],NULL,4096,SPLICE_F_NONBLOCK)==4096);CHECK(tee(p[0],q[1],4096,SPLICE_F_NONBLOCK)==4096);
  memset(guard,0xa5,sizeof(guard));CHECK(read(q[0],guard+16,4096)==4096);CHECK(fill_is(guard+16,4096,0)&&fill_is(guard,16,0xa5)&&fill_is(guard+4112,sizeof(guard)-4112,0xa5));memset(guard,0xa5,sizeof(guard));CHECK(read(p[0],guard+16,4096)==4096);CHECK(fill_is(guard+16,4096,0)&&fill_is(guard,16,0xa5)&&fill_is(guard+4112,sizeof(guard)-4112,0xa5));
  CHECK(close(p[1])==0&&close(q[1])==0);CHECK(read(p[0],guard,1)==0&&read(q[0],guard,1)==0);CHECK(close(p[0])==0&&close(q[0])==0&&close(zero)==0);
  struct stat metadata;CHECK(fstat(source,&metadata)==0&&metadata.st_size==12288&&metadata.st_nlink==0);CHECK(close(source)==0&&close(output)==0&&close(tail)==0);
  printf("%u,%u,0,12288,8192,17,4116,8188,4093,4096,%d\n",index,checks,empty);
 }
 return 0;
}
