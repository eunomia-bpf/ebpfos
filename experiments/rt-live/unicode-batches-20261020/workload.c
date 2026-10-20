// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/kd.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <termios.h>
#include <unistd.h>
static int output(int fd,const void *data,size_t size)
{
 const char *p=data;
 while(size){ssize_t n=write(fd,p,size);if(n<0&&errno==EINTR)continue;if(n<=0)return 1;p+=n;size-=n;}
 return 0;
}
static unsigned encode(uint32_t cp,unsigned char *s)
{
 if(cp<0x80){s[0]=cp;return 1;}
 if(cp<0x800){s[0]=0xc0|(cp>>6);s[1]=0x80|(cp&63);return 2;}
 if(cp<0x10000){s[0]=0xe0|(cp>>12);s[1]=0x80|((cp>>6)&63);s[2]=0x80|(cp&63);return 3;}
 s[0]=0xf0|(cp>>18);s[1]=0x80|((cp>>12)&63);s[2]=0x80|((cp>>6)&63);s[3]=0x80|(cp&63);return 4;
}
static int sample(int tty,int attributes,int unicode,unsigned index,uint32_t cp,unsigned prefix)
{
 const char reset[]="\033%G\033[2J\033[H";
 if(output(tty,reset,sizeof(reset)-1))return 1;
 unsigned char text[256];if(prefix>240)return 1;memset(text,'A',prefix);unsigned bytes=prefix+encode(cp,text+prefix);text[bytes++]='Q';
 if(output(tty,text,bytes)||tcdrain(tty))return 2;
 unsigned char header[4];uint32_t cells[16];
 if(pread(attributes,header,sizeof(header),0)!=sizeof(header)||pread(unicode,cells,sizeof(cells),0)!=sizeof(cells))return 3;
 if(!header[0]||header[1]<8||header[2]>=header[1]||header[3]>=header[0])return 4;
 uint64_t checksum=0;for(unsigned i=0;i<16;i++)checksum=checksum*UINT64_C(1099511628211)+cells[i];
 printf("%u,%u,%u,%u,%u,%u,%u,%llu,0\n",index,cp,prefix,header[2],header[3],header[0],header[1],(unsigned long long)checksum);
 return 0;
}
int main(void)
{
 int tty=open("/dev/tty1",O_RDWR|O_NOCTTY|O_CLOEXEC);if(tty<0){perror("tty");return 10;}
 struct termios previous,raw;if(tcgetattr(tty,&previous))return 11;raw=previous;cfmakeraw(&raw);
 if(tcsetattr(tty,TCSANOW,&raw)||ioctl(tty,KDSETMODE,KD_TEXT))return 12;
 const char warm[]="\033%G\344\270\200";if(output(tty,warm,sizeof(warm)-1)||tcdrain(tty))return 13;
 int attributes=open("/dev/vcsa1",O_RDONLY|O_CLOEXEC),unicode=open("/dev/vcsu1",O_RDONLY|O_CLOEXEC);if(attributes<0||unicode<0){perror("screen");return 14;}
 uint32_t points[]={0x20,0x41,0x7e,0xa0,0x300,0x301,0x34f,0x61c,0x1100,0x1160,0x200b,0x200c,0x200d,0x202a,0x2060,0x3000,0x4e00,0xac00,0xfe0e,0xfe0f,0xfeff,0xff01,0x1f3fb,0x1f600,0x1fae8,0x20000,0x2fffd,0xe0100,0xe01ef,0x10ffff};
 puts("index,codepoint,prefix,x,y,rows,columns,unicode_checksum,errors");unsigned index=0;
 for(unsigned repeat=0;repeat<4;repeat++)for(unsigned i=0;i<sizeof(points)/sizeof(points[0]);i++){
  int rc=sample(tty,attributes,unicode,index++,points[i],repeat==3?79:1);if(rc){fprintf(stderr,"screen sample %u failed %d\n",index-1,rc);return 20+rc;}
 }
 if(tcsetattr(tty,TCSANOW,&previous)||close(unicode)||close(attributes)||close(tty))return 30;
 return 0;
}
