/* SPDX-License-Identifier: GPL-2.0-only */
/* Ordinary terminal client: flush input and retain the terminal settings. */
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <termios.h>
#include <unistd.h>
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 int fd=open(argv[1],O_RDONLY|O_NOCTTY|O_CLOEXEC);
 if(fd<0){perror("open terminal");return 3;}
 struct termios before={0},after={0};
 if(tcgetattr(fd,&before)){perror("read terminal");return 4;}
 for(unsigned i=0;i<4;++i)
  if(tcflush(fd,TCIFLUSH)){perror("flush terminal input");return 5;}
 if(tcgetattr(fd,&after)){perror("reread terminal");return 6;}
 if(memcmp(&before,&after,sizeof(before))){fputs("terminal settings changed\n",stderr);return 7;}
 if(close(fd)){perror("close terminal");return 8;}
 puts("terminal-input-flush 4 checked settings-retained");return 0;
}
