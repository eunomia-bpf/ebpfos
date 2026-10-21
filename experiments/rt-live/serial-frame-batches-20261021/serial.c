// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <termios.h>
#include <unistd.h>
int main(void)
{
 int serial=open("/dev/ttyS0",O_RDWR|O_NOCTTY|O_NONBLOCK);if(serial<0){perror("open ttyS0");return 1;}struct termios saved;if(tcgetattr(serial,&saved)){perror("serial tcgetattr");return 1;}int failed=0;
 const tcflag_t sizes[4]={CS5,CS6,CS7,CS8};const speed_t rates[4]={B9600,B19200,B38400,B115200};
 puts("case,size_index,stop_bits,parity,rate_index,requested_flags,actual_flags,input_rate,output_rate");
 for(unsigned i=0;i<64;i++){
  unsigned size=i%4,stop=i/4%2,parity=i/8%2,rate=i/16;struct termios wanted=saved,actual;tcflag_t mask=CSIZE|CSTOPB|PARENB|PARODD|CRTSCTS;
  wanted.c_cflag=(wanted.c_cflag&~mask)|sizes[size]|CLOCAL|CREAD|(stop?CSTOPB:0)|(parity?PARENB:0);
  if(cfsetispeed(&wanted,rates[rate])||cfsetospeed(&wanted,rates[rate])||tcsetattr(serial,TCSANOW,&wanted)||tcgetattr(serial,&actual)){perror("serial settings");failed=1;break;}
  if((actual.c_cflag&mask)!=(wanted.c_cflag&mask)||cfgetispeed(&actual)!=rates[rate]||cfgetospeed(&actual)!=rates[rate]){fprintf(stderr,"serial readback case %u flags %u wanted %u errno %d\n",i,(unsigned)(actual.c_cflag&mask),(unsigned)(wanted.c_cflag&mask),errno);failed=1;break;}
  printf("%u,%u,%u,%u,%u,%u,%u,%u,%u\n",i,size,1+stop,parity,rate,(unsigned)(wanted.c_cflag&mask),(unsigned)(actual.c_cflag&mask),(unsigned)cfgetispeed(&actual),(unsigned)cfgetospeed(&actual));
 }
 if(tcsetattr(serial,TCSANOW,&saved)||close(serial)){perror("serial restore");return 1;}return failed;
}
