// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <termios.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"file callback case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
int main(void) {
 const char *node="/tmp/rt-callback-full",*fifo="/tmp/rt-callback-fifo",*random="/tmp/rt-callback-random";
 if(mknod(node,S_IFCHR|0600,makedev(1,7))||mkfifo(fifo,0600)||mknod(random,S_IFCHR|0600,makedev(1,9)))return 2;
 puts("case,checks,errors,seek_errno,pread_errno,pwrite_errno,full_position,random_position,pipe_byte,fifo_byte,pty_byte");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;unsigned char byte=0,expected=index+1;int full=open(node,O_RDWR|O_CLOEXEC);CHECK(full>=0);
  CHECK(lseek(full,17,SEEK_SET)==0);CHECK(lseek(full,-19,SEEK_END)==0);int copy=dup(full);CHECK(copy>=0);CHECK(lseek(copy,0,SEEK_CUR)==0);CHECK(close(copy)==0);CHECK(close(full)==0);
  int rng=open(random,O_RDONLY|O_CLOEXEC);CHECK(rng>=0);CHECK(lseek(rng,17,SEEK_SET)==0);CHECK(lseek(rng,-19,SEEK_END)==0);copy=dup(rng);CHECK(copy>=0);CHECK(lseek(copy,0,SEEK_CUR)==0);CHECK(close(copy)==0);CHECK(close(rng)==0);
  int ends[2];CHECK(pipe2(ends,O_CLOEXEC)==0);
  errno=0;off_t position=lseek(ends[0],0,SEEK_CUR);int seek_error=errno;CHECK(position==-1&&seek_error==ESPIPE);
  errno=0;ssize_t count=pread(ends[0],&byte,1,0);int pread_error=errno;CHECK(count==-1&&pread_error==ESPIPE);
  errno=0;count=pwrite(ends[1],&expected,1,0);int pwrite_error=errno;CHECK(count==-1&&pwrite_error==ESPIPE);
  CHECK(write(ends[1],&expected,1)==1);CHECK(read(ends[0],&byte,1)==1&&byte==expected);CHECK(close(ends[0])==0);CHECK(close(ends[1])==0);
  int named=open(fifo,O_RDWR|O_CLOEXEC);CHECK(named>=0);errno=0;CHECK(lseek(named,0,SEEK_SET)==-1&&errno==ESPIPE);CHECK(write(named,&expected,1)==1);CHECK(read(named,&byte,1)==1&&byte==expected);CHECK(close(named)==0);
  int master=posix_openpt(O_RDWR|O_NOCTTY|O_CLOEXEC);CHECK(master>=0);CHECK(grantpt(master)==0);CHECK(unlockpt(master)==0);char name[128];CHECK(ptsname_r(master,name,sizeof(name))==0);
  int slave=open(name,O_RDWR|O_NOCTTY|O_CLOEXEC);CHECK(slave>=0);struct termios settings;CHECK(tcgetattr(slave,&settings)==0);cfmakeraw(&settings);CHECK(tcsetattr(slave,TCSANOW,&settings)==0);
  errno=0;CHECK(lseek(master,0,SEEK_CUR)==-1&&errno==ESPIPE);errno=0;CHECK(lseek(slave,0,SEEK_CUR)==-1&&errno==ESPIPE);
  errno=0;CHECK(pread(slave,&byte,1,0)==-1&&errno==ESPIPE);errno=0;CHECK(pwrite(master,&expected,1,0)==-1&&errno==ESPIPE);
  CHECK(write(master,&expected,1)==1);CHECK(read(slave,&byte,1)==1&&byte==expected);CHECK(write(slave,&expected,1)==1);CHECK(read(master,&byte,1)==1&&byte==expected);CHECK(close(slave)==0);CHECK(close(master)==0);
  printf("%u,%u,0,%d,%d,%d,0,0,%u,%u,%u\n",index,checks,seek_error,pread_error,pwrite_error,expected,expected,expected);
 }
 if(unlink(node)||unlink(fifo)||unlink(random))return 3;
 return 0;
}
