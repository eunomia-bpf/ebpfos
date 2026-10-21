// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <termios.h>
#include <unistd.h>
#include <stdint.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
static const unsigned colors[8][3]={{0,0,0},{255,0,0},{0,255,0},{0,0,255},{85,85,85},{170,170,170},{255,255,255},{120,50,200}};
int main(void)
{
 int terminal=open("/dev/tty1",O_RDWR|O_NOCTTY);if(terminal<0){perror("open tty1");return 1;}struct termios old,raw;if(tcgetattr(terminal,&old)){perror("tcgetattr");return 1;}raw=old;raw.c_oflag&=~OPOST;if(tcsetattr(terminal,TCSANOW,&raw)){perror("tcsetattr");return 1;}
 int screen=open("/dev/vcsa1",O_RDONLY);if(screen<0){perror("open vcsa1");return 1;}unsigned char header[4];if(pread(screen,header,4,0)!=4||header[0]<2||header[1]<2){perror("screen geometry");return 1;}unsigned rows=header[0],columns=header[1];
 if(mknod("/dev/vcsu1",S_IFCHR|0600,makedev(7,65))&&errno!=EEXIST){perror("mknod vcsu1");return 1;}int unicode=open("/dev/vcsu1",O_RDONLY);if(unicode<0){perror("open vcsu1");return 1;}uint32_t initial;if(pread(unicode,&initial,4,0)!=4){perror("initial Unicode read");return 1;}
 puts("case,rows,columns,row,column,cursor_x,cursor_y,character,attribute,unicode_expected,unicode_actual,unicode_glyph");
 for(unsigned i=0;i<64;i++){
  const unsigned*f=colors[i%8],*b=colors[i/8];unsigned row=i%rows+1,column=i%(columns-1)+1;char character='A'+i%26,command[256];int n=snprintf(command,sizeof(command),"\033[0m\033[2J\033[%u;%uH\033[38;2;%u;%u;%um\033[48;2;%u;%u;%um%c",row,column,f[0],f[1],f[2],b[0],b[1],b[2],character);
  if(n<=0||(unsigned)n>=sizeof(command)||write(terminal,command,n)!=n){perror("console write");return 1;}unsigned char cell[2];off_t offset=4+2*((row-1)*columns+column-1);
  if(pread(screen,header,4,0)!=4||pread(screen,cell,2,offset)!=2||header[0]!=rows||header[1]!=columns||header[2]!=column||header[3]!=row-1||cell[0]!=(unsigned char)character){fprintf(stderr,"console readback case %u cursor %u,%u cell %u errno %d\n",i,header[2],header[3],cell[0],errno);return 1;}
  unsigned char ascii_character=cell[0],ascii_attribute=cell[1];static const char*texts[]={"A","\xc2\xa3","\xc3\xa9","\xce\xa9"};static const uint32_t points[]={65,163,233,937};n=snprintf(command,sizeof(command),"\033%%G\033[%u;%uH%s",row,column,texts[i%4]);if(n<=0||(unsigned)n>=sizeof(command)||write(terminal,command,n)!=n){perror("Unicode console write");return 1;}
  uint32_t code=0;if(pread(unicode,&code,4,4*((row-1)*columns+column-1))!=4||pread(screen,header,4,0)!=4||pread(screen,cell,2,offset)!=2||code!=points[i%4]||header[2]!=column||header[3]!=row-1){fprintf(stderr,"Unicode readback case %u wanted %u got %u cursor %u,%u errno %d\n",i,points[i%4],code,header[2],header[3],errno);return 1;}
  printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",i,rows,columns,row,column,header[2],header[3],ascii_character,ascii_attribute,points[i%4],code,cell[0]);
 }
 if(tcsetattr(terminal,TCSANOW,&old)||close(unicode)||close(screen)||close(terminal)){perror("console cleanup");return 1;}return 0;
}
