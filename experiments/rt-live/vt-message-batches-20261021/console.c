// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/kd.h>
#include <linux/tiocl.h>
#include <poll.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <termios.h>
#include <unistd.h>
static int redirect_get(int fd)
{unsigned char op=TIOCL_GETKMSGREDIRECT;return ioctl(fd,TIOCLINUX,&op)<0?-1:op;}
static int redirect_set(int fd,unsigned value)
{unsigned char op[2]={TIOCL_SETKMSGREDIRECT,value};return ioctl(fd,TIOCLINUX,op);}
static int ready(int fd)
{struct pollfd p={.fd=fd,.events=POLLOUT};int n=poll(&p,1,0);return n<0?-1:!!(p.revents&POLLOUT);}
#define CONSOLE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"VT messages case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 int fd=open("/dev/tty1",O_RDWR|O_NOCTTY);if(fd<0)return 1;int original=redirect_get(fd),discipline=-1;if(original<0||ioctl(fd,TIOCGETD,&discipline)||discipline!=0||tcflow(fd,TCOON))return 2;
 puts("case,checks,errors,first,second,ready,stopped,resumed,ldisc_errno,width,height,charcount");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;int first=test%2,second=1-first;
  CONSOLE_CHECK("set and read first message destination",redirect_set(fd,first)==0&&redirect_get(fd)==first);CONSOLE_CHECK("replace and read message destination",redirect_set(fd,second)==0&&redirect_get(fd)==second);
  int writable=ready(fd);CONSOLE_CHECK("console starts writable",writable==1);CONSOLE_CHECK("stop console output",tcflow(fd,TCOOFF)==0);int stopped=ready(fd);CONSOLE_CHECK("stopped console is not writable",stopped==0);CONSOLE_CHECK("resume console output",tcflow(fd,TCOON)==0);int resumed=ready(fd);CONSOLE_CHECK("resumed console is writable",resumed==1);
  int ntty=0;CONSOLE_CHECK("retain supported line discipline",ioctl(fd,TIOCSETD,&ntty)==0);int unsupported=27;errno=0;int changed=ioctl(fd,TIOCSETD,&unsupported),saved=errno;CONSOLE_CHECK("unsupported discipline is refused",changed==-1&&saved>0);discipline=-1;CONSOLE_CHECK("refusal preserves line discipline",ioctl(fd,TIOCGETD,&discipline)==0&&discipline==0);
  struct console_font_op font={.op=KD_FONT_OP_GET,.width=64,.height=128,.charcount=512};CONSOLE_CHECK("query installed console font",ioctl(fd,KDFONTOP,&font)==0&&font.width>0&&font.height>0&&font.charcount>0);
  CONSOLE_CHECK("restore original message destination",redirect_set(fd,original)==0&&redirect_get(fd)==original);
  printf("%u,%u,%u,%d,%d,%d,%d,%d,%d,%u,%u,%u\n",test,checks,errors,first,second,writable,stopped,resumed,saved,font.width,font.height,font.charcount);if(errors){tcflow(fd,TCOON);redirect_set(fd,original);return 3;}
 }
 return close(fd)?4:0;
}
