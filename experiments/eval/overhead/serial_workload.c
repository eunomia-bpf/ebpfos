// SPDX-License-Identifier: GPL-2.0-only
// Ordinary UART writes/reads; an external byte echo supplies the peer.
#define _GNU_SOURCE
#include <sys/prctl.h>
#include <sys/stat.h>
#include <termios.h>
#include <poll.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <time.h>

static uint64_t ns(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;
 return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static int transfer(int fd,unsigned char *p,size_t n,int sending) {
 uint64_t deadline=ns()+3000000000ULL;
 while(n) {
  if(ns()>deadline)return -1;
  struct pollfd wait={fd,sending?POLLOUT:POLLIN,0};
  int rc=poll(&wait,1,100);if(rc<0&&errno==EINTR)continue;
  if(rc<0||(wait.revents&(POLLERR|POLLHUP|POLLNVAL)))return -1;
  if(!rc)continue;
  ssize_t count=sending?write(fd,p,n):read(fd,p,n);
  if(count<0&&(errno==EAGAIN||errno==EINTR))continue;
  if(count<=0)return -1;
  p+=count;n-=count;
 }
 return 0;
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 if(prctl(PR_SET_NAME,"ev-serial",0,0,0))return 3;
 int fd=open("/dev/ttyS1",O_RDWR|O_NOCTTY|O_NONBLOCK|O_CLOEXEC);
 if(fd<0){perror("open ttyS1");return 4;}
 struct termios old,raw;struct stat st;
 if(tcgetattr(fd,&old)||fstat(fd,&st))return 5;
 raw=old;cfmakeraw(&raw);raw.c_cflag|=CLOCAL|CREAD;
 raw.c_cflag&=~CRTSCTS;raw.c_cc[VMIN]=1;raw.c_cc[VTIME]=0;
 if(cfsetispeed(&raw,B115200)||cfsetospeed(&raw,B115200)||tcsetattr(fd,TCSANOW,&raw)||tcflush(fd,TCIOFLUSH))return 6;
 char path[512];if(snprintf(path,sizeof(path),"%s-serial.csv",argv[1])>=(int)sizeof(path))return 7;
 FILE *out=fopen(path,"w");if(!out)return 8;
 fputs("case,pid,device,packets,packet_bytes,begin_ns,end_ns,duration_ns,ns_per_packet,bytes_checked,data_ok\n",out);
 unsigned char send[256],receive[256];
 int save_packets=getenv("EV_SERIAL_PACKETS")!=NULL;
 uint64_t packet_begin[2][64],packet_end[2][64];
 for(unsigned which=0;which<2;++which) {
  unsigned size=which?256:16,rounds=64;
  uint64_t begin=ns();
  for(unsigned sequence=0;sequence<rounds;++sequence) {
   if(save_packets)packet_begin[which][sequence]=ns();
   for(unsigned j=0;j<size;++j)send[j]=(unsigned char)(sequence*131+j*17+which*23);
   if(transfer(fd,send,size,1)||transfer(fd,receive,size,0)||memcmp(send,receive,size)){
    fprintf(stderr,"UART echo failed case=%u sequence=%u errno=%d\n",which,sequence,errno);return 9;
   }
   if(save_packets)packet_end[which][sequence]=ns();
  }
  uint64_t end=ns();
  fprintf(out,"%u,%ld,%llu,%u,%u,%llu,%llu,%llu,%.3f,%u,1\n",which,(long)getpid(),(unsigned long long)st.st_rdev,rounds,size,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),(double)(end-begin)/rounds,rounds*size);
  fflush(out);
 }
 if(tcsetattr(fd,TCSANOW,&old)||close(fd)||fclose(out))return 10;
 if(save_packets) {
  if(snprintf(path,sizeof(path),"%s-packets.csv",argv[1])>=(int)sizeof(path))return 11;
  out=fopen(path,"w");if(!out)return 12;
  fputs("case,pid,packet,packet_bytes,begin_ns,end_ns,duration_ns,data_ok\n",out);
  for(unsigned which=0;which<2;++which)for(unsigned sequence=0;sequence<64;++sequence)
   fprintf(out,"%u,%ld,%u,%u,%llu,%llu,%llu,1\n",which,(long)getpid(),sequence,which?256:16,(unsigned long long)packet_begin[which][sequence],(unsigned long long)packet_end[which][sequence],(unsigned long long)(packet_end[which][sequence]-packet_begin[which][sequence]));
  if(fclose(out))return 13;
 }
 puts("EV_SERIAL_OK cases=2 packets=128 bytes_checked=17408 ordered_echo=1");return 0;
}
