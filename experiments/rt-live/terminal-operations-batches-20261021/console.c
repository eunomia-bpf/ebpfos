// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <termios.h>
#include <unistd.h>
static int writable(int fd)
{struct pollfd p={.fd=fd,.events=POLLOUT};return poll(&p,1,0)<0?-1:!!(p.revents&POLLOUT);}
static int receive(int fd,void*buffer,unsigned size)
{unsigned done=0;while(done<size){struct pollfd p={.fd=fd,.events=POLLIN};if(poll(&p,1,2000)!=1)return -1;ssize_t n=read(fd,(char*)buffer+done,size-done);if(n<0&&errno==EAGAIN)continue;if(n<=0)return -1;done+=n;}return 0;}
#define TERM_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"terminal operations case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 puts("case,checks,errors,master_ready,master_stopped,master_resumed,slave_ready,slave_stopped,slave_resumed,master_to_slave,slave_to_master,glyph");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0,number=0;int unlock=0,master=open("/dev/ptmx",O_RDWR|O_NOCTTY|O_NONBLOCK);if(master<0)return 1;
  TERM_CHECK("unlock pseudoterminal slave",ioctl(master,TIOCGPTN,&number)==0&&ioctl(master,TIOCSPTLCK,&unlock)==0);char path[64];snprintf(path,sizeof(path),"/dev/pts/%u",number);int slave=open(path,O_RDWR|O_NOCTTY|O_NONBLOCK);TERM_CHECK("open pseudoterminal slave",slave>=0);if(errors)return 2;
  struct termios settings;TERM_CHECK("read slave settings",tcgetattr(slave,&settings)==0);cfmakeraw(&settings);TERM_CHECK("set raw pseudoterminal mode",tcsetattr(slave,TCSANOW,&settings)==0);
  int mr=writable(master);TERM_CHECK("master starts writable",mr==1);TERM_CHECK("stop master output",tcflow(master,TCOOFF)==0);int ms=writable(master);TERM_CHECK("stopped master is not writable",ms==0);TERM_CHECK("resume master output",tcflow(master,TCOON)==0);int ma=writable(master);TERM_CHECK("master becomes writable again",ma==1);
  int sr=writable(slave);TERM_CHECK("slave starts writable",sr==1);TERM_CHECK("stop slave output",tcflow(slave,TCOOFF)==0);int ss=writable(slave);TERM_CHECK("stopped slave is not writable",ss==0);TERM_CHECK("resume slave output",tcflow(slave,TCOON)==0);int sa=writable(slave);TERM_CHECK("slave becomes writable again",sa==1);
  uint64_t sent[4],received[6];for(unsigned i=0;i<4;i++)sent[i]=UINT64_C(0x1234567800000000)+8*test+i;memset(received,0x5a,sizeof(received));TERM_CHECK("send complete master payload",write(master,sent,sizeof(sent))==sizeof(sent));TERM_CHECK("slave receives every master byte",receive(slave,received+1,sizeof(sent))==0&&!memcmp(sent,received+1,sizeof(sent))&&received[0]==UINT64_C(0x5a5a5a5a5a5a5a5a)&&received[5]==UINT64_C(0x5a5a5a5a5a5a5a5a));
  for(unsigned i=0;i<4;i++)sent[i]+=4;memset(received,0x5a,sizeof(received));TERM_CHECK("send complete slave payload",write(slave,sent,sizeof(sent))==sizeof(sent));TERM_CHECK("master receives every slave byte",receive(master,received+1,sizeof(sent))==0&&!memcmp(sent,received+1,sizeof(sent))&&received[0]==UINT64_C(0x5a5a5a5a5a5a5a5a)&&received[5]==UINT64_C(0x5a5a5a5a5a5a5a5a));
  int console=open("/dev/tty1",O_RDWR|O_NOCTTY),screen=open("/dev/vcsa1",O_RDWR);TERM_CHECK("open console and screen",console>=0&&screen>=0);if(errors)return 3;
  unsigned char header[4],original[2],cell[2];TERM_CHECK("read original screen position and cell",pread(screen,header,sizeof(header),0)==sizeof(header)&&pread(screen,original,sizeof(original),4)==sizeof(original));char glyph='A'+test%26,output[5]={'\033','[','H',glyph,0};TERM_CHECK("write glyph at console origin",write(console,output,4)==4);TERM_CHECK("screen contains written glyph",pread(screen,cell,sizeof(cell),4)==sizeof(cell)&&cell[0]==(unsigned char)glyph);
  TERM_CHECK("restore original screen cell",pwrite(screen,original,sizeof(original),4)==sizeof(original));int length=snprintf(path,sizeof(path),"\033[%u;%uH",header[3]+1,header[2]+1);TERM_CHECK("restore original cursor",write(console,path,length)==length);unsigned char after[4];TERM_CHECK("cursor position restored",pread(screen,after,sizeof(after),0)==sizeof(after)&&!memcmp(after,header,sizeof(after)));TERM_CHECK("original screen cell restored",pread(screen,cell,sizeof(cell),4)==sizeof(cell)&&!memcmp(cell,original,sizeof(cell)));
  TERM_CHECK("close console and screen handles",close(screen)==0&&close(console)==0);TERM_CHECK("close both pseudoterminal ends",close(slave)==0&&close(master)==0);
  printf("%u,%u,%u,%d,%d,%d,%d,%d,%d,32,32,%u\n",test,checks,errors,mr,ms,ma,sr,ss,sa,(unsigned char)glyph);if(errors)return 4;
 }
 return 0;
}
