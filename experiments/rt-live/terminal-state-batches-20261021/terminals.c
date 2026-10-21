// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <termios.h>
#include <unistd.h>
#define TERMINALS 64
int main(void)
{
 if(mkdir("/dev/pts",0755)&&errno!=EEXIST)return 1;
 if(mount("devpts","/dev/pts","devpts",0,0)&&errno!=EBUSY)return 1;
 if(symlink("/dev/pts/ptmx","/dev/ptmx")&&errno!=EEXIST)return 1;
 int masters[TERMINALS],slaves[TERMINALS];
 for(unsigned i=0;i<TERMINALS;i++){
  masters[i]=open("/dev/ptmx",O_RDWR|O_NOCTTY);if(masters[i]<0)return 1;
  unsigned number;int unlock=0;if(ioctl(masters[i],TIOCGPTN,&number)||ioctl(masters[i],TIOCSPTLCK,&unlock))return 1;
  char name[64];snprintf(name,sizeof(name),"/dev/pts/%u",number);slaves[i]=open(name,O_RDWR|O_NOCTTY);if(slaves[i]<0)return 1;
  struct termios settings;if(tcgetattr(slaves[i],&settings))return 1;cfmakeraw(&settings);if(tcsetattr(slaves[i],TCSANOW,&settings))return 1;
 }
 puts("case,bytes,master_to_slave,slave_to_master");
 for(unsigned i=0;i<TERMINALS;i++){
  uint64_t sent=0x1234567800000000ULL+i,reply=0x8765432100000000ULL+i,actual=0;
  if(write(masters[i],&sent,8)!=8||read(slaves[i],&actual,8)!=8||actual!=sent)return 1;
  if(write(slaves[i],&reply,8)!=8||read(masters[i],&actual,8)!=8||actual!=reply)return 1;
  printf("%u,8,%llu,%llu\n",i,(unsigned long long)sent,(unsigned long long)reply);
  if(close(slaves[i])||close(masters[i]))return 1;
 }
 return 0;
}
