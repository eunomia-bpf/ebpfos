// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/kd.h>
#include <linux/tiocl.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>
static int shift_get(int fd)
{unsigned char op=TIOCL_GETSHIFTSTATE;return ioctl(fd,TIOCLINUX,&op)<0?-1:op;}
#define KEY_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"keyboard case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 int fd=open("/dev/tty1",O_RDWR|O_NOCTTY),original_mode=-1,original_meta=-1;
 if(fd<0||ioctl(fd,KDGKBMODE,&original_mode)||ioctl(fd,KDGKBMETA,&original_meta))return 1;
 const int modes[]={K_XLATE,K_UNICODE,K_RAW,K_MEDIUMRAW,K_OFF};
 puts("case,checks,errors,mode,meta,shift,mode_errno,meta_errno,original_mode,original_meta");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;int mode=modes[test%5],meta=test%2?K_ESCPREFIX:K_METABIT,observed=-1;
  KEY_CHECK("set keyboard mode",ioctl(fd,KDSKBMODE,mode)==0);KEY_CHECK("query selected keyboard mode",ioctl(fd,KDGKBMODE,&observed)==0&&observed==mode);
  KEY_CHECK("set meta convention",ioctl(fd,KDSKBMETA,meta)==0);observed=-1;KEY_CHECK("query selected meta convention",ioctl(fd,KDGKBMETA,&observed)==0&&observed==meta);
  int shift=shift_get(fd);KEY_CHECK("query shift state",shift>=0);KEY_CHECK("idle shift state remains unchanged",shift_get(fd)==shift);
  KEY_CHECK("restore original keyboard mode",ioctl(fd,KDSKBMODE,original_mode)==0);KEY_CHECK("restore original meta convention",ioctl(fd,KDSKBMETA,original_meta)==0);
  observed=-1;KEY_CHECK("original keyboard mode restored",ioctl(fd,KDGKBMODE,&observed)==0&&observed==original_mode);observed=-1;KEY_CHECK("original meta convention restored",ioctl(fd,KDGKBMETA,&observed)==0&&observed==original_meta);
  errno=0;int result=ioctl(fd,KDSKBMODE,99),mode_error=errno;KEY_CHECK("unknown keyboard mode is refused",result==-1&&mode_error==EINVAL);observed=-1;KEY_CHECK("mode refusal preserves original state",ioctl(fd,KDGKBMODE,&observed)==0&&observed==original_mode);
  errno=0;result=ioctl(fd,KDSKBMETA,99);int meta_error=errno;KEY_CHECK("unknown meta convention is refused",result==-1&&meta_error==EINVAL);observed=-1;KEY_CHECK("meta refusal preserves original state",ioctl(fd,KDGKBMETA,&observed)==0&&observed==original_meta);
  printf("%u,%u,%u,%d,%d,%d,%d,%d,%d,%d\n",test,checks,errors,mode,meta,shift,mode_error,meta_error,original_mode,original_meta);
  if(errors){ioctl(fd,KDSKBMODE,original_mode);ioctl(fd,KDSKBMETA,original_meta);return 2;}
 }
 return close(fd)?3:0;
}
