// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/uio.h>
#include <unistd.h>
static unsigned char inaccessible[4096]__attribute__((aligned(4096)));
#define NULL_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"null scalar case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 puts("case,checks,errors,readv,writev,ignored_readv,ignored_writev,splice_prefix,splice_tail,zero_splice,empty_errno,eof,scalar_read,scalar_write,pread,pwrite,ignored_read,ignored_write");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;int device=open("/dev/null",O_RDWR|O_CLOEXEC),zero=open("/dev/zero",O_WRONLY|O_CLOEXEC);NULL_CHECK("open null and zero devices",device>=0&&zero>=0);if(errors)return 1;
  uint64_t payload[4],target[6];for(unsigned i=0;i<4;i++)payload[i]=UINT64_C(0x1122334400000000)+4*test+i;memset(target,0x5a,sizeof(target));
  NULL_CHECK("scalar null read returns EOF",read(device,target+1,32)==0);
  uint64_t scalar_changed=0;for(unsigned i=0;i<6;i++)scalar_changed|=target[i]^UINT64_C(0x5a5a5a5a5a5a5a5a);NULL_CHECK("scalar EOF preserves user bytes and guards",scalar_changed==0);
  NULL_CHECK("scalar null write accepts complete payload",write(device,payload,32)==32);
  NULL_CHECK("positioned null read returns EOF",pread(device,target+1,32,37)==0);
  NULL_CHECK("positioned null write accepts complete payload",pwrite(device,payload,32,41)==32);
  NULL_CHECK("scalar null read ignores null buffer",read(device,0,16)==0);
  NULL_CHECK("scalar null write ignores null buffer",write(device,0,16)==16);
  NULL_CHECK("zero scalar read ignores null buffer",read(device,0,0)==0);
  NULL_CHECK("zero scalar write ignores null buffer",write(device,0,0)==0);
  NULL_CHECK("positioned calls leave device position unchanged",lseek(device,0,SEEK_CUR)==0);
  NULL_CHECK("zero device shares scalar discard callback",write(zero,payload,16)==16);
  NULL_CHECK("zero device positioned discard accepts payload",pwrite(zero,payload,16,53)==16);
  struct iovec read_vectors[3]={{target+1,3},{0,0},{(unsigned char*)(target+1)+3,29}},write_vectors[3]={{payload,3},{0,0},{(unsigned char*)payload+3,29}};
  NULL_CHECK("null vectored read returns EOF",readv(device,read_vectors,3)==0);uint64_t changed=0;for(unsigned i=0;i<6;i++)changed|=target[i]^UINT64_C(0x5a5a5a5a5a5a5a5a);NULL_CHECK("null EOF leaves all user bytes unchanged",changed==0);NULL_CHECK("null vectored write accepts every byte",writev(device,write_vectors,3)==32);
  NULL_CHECK("protect unused user buffer",mprotect(inaccessible,sizeof(inaccessible),PROT_NONE)==0);if(errors)return 2;struct iovec ignored={inaccessible,16};NULL_CHECK("null read does not access protected vector",readv(device,&ignored,1)==0);NULL_CHECK("null write does not access protected vector",writev(device,&ignored,1)==16);NULL_CHECK("scalar read ignores protected buffer",read(device,inaccessible,16)==0);NULL_CHECK("scalar write ignores protected buffer",write(device,inaccessible,16)==16);NULL_CHECK("positioned read ignores protected buffer",pread(device,inaccessible,16,61)==0);NULL_CHECK("positioned write ignores protected buffer",pwrite(device,inaccessible,16,67)==16);NULL_CHECK("restore unused user buffer permissions",mprotect(inaccessible,sizeof(inaccessible),PROT_READ|PROT_WRITE)==0);if(errors)return 2;unsigned char dirty=0;for(unsigned i=0;i<sizeof(inaccessible);i++)dirty|=inaccessible[i];NULL_CHECK("unused protected page remains zero",dirty==0);
  int pipefd[2];NULL_CHECK("create nonblocking splice source",pipe2(pipefd,O_NONBLOCK|O_CLOEXEC)==0);if(errors)return 3;NULL_CHECK("queue complete splice payload",write(pipefd[1],payload,sizeof(payload))==sizeof(payload));NULL_CHECK("splice seventeen bytes to null",splice(pipefd[0],0,device,0,17,SPLICE_F_NONBLOCK)==17);int queued=-1;NULL_CHECK("null splice consumes only its prefix",ioctl(pipefd[0],FIONREAD,&queued)==0&&queued==15);NULL_CHECK("splice remaining bytes to null",splice(pipefd[0],0,device,0,64,SPLICE_F_NONBLOCK)==15);NULL_CHECK("null splice drains complete payload",ioctl(pipefd[0],FIONREAD,&queued)==0&&queued==0);
  errno=0;ssize_t result=splice(pipefd[0],0,device,0,1,SPLICE_F_NONBLOCK);int empty_error=errno;NULL_CHECK("empty source with live writer returns EAGAIN",result==-1&&empty_error==EAGAIN);NULL_CHECK("close source writer",close(pipefd[1])==0);NULL_CHECK("null splice returns zero at source EOF",splice(pipefd[0],0,device,0,1,SPLICE_F_NONBLOCK)==0);NULL_CHECK("close drained source reader",close(pipefd[0])==0);
  NULL_CHECK("create zero-device splice source",pipe2(pipefd,O_NONBLOCK|O_CLOEXEC)==0);if(errors)return 4;NULL_CHECK("queue zero-device payload",write(pipefd[1],payload,16)==16);NULL_CHECK("zero device discards complete splice payload",splice(pipefd[0],0,zero,0,16,SPLICE_F_NONBLOCK)==16);NULL_CHECK("zero-device splice drains only source",ioctl(pipefd[0],FIONREAD,&queued)==0&&queued==0);NULL_CHECK("close zero-device source ends",close(pipefd[0])==0&&close(pipefd[1])==0);
  NULL_CHECK("device seeks retain zero position",lseek(device,12345,SEEK_SET)==0&&lseek(device,0,SEEK_CUR)==0&&lseek(zero,98765,SEEK_SET)==0&&lseek(zero,0,SEEK_CUR)==0);NULL_CHECK("close device descriptors",close(zero)==0&&close(device)==0);
  printf("%u,%u,%u,0,32,0,16,17,15,16,%d,0,0,32,0,32,0,16\n",test,checks,errors,empty_error);if(errors)return 5;
 }
 return 0;
}
