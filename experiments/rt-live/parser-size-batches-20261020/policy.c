// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int log_reader=-1,log_writer=-1;
static int read_mode(char *buffer,size_t capacity)
{
 int fd=open("/proc/sys/kernel/printk_devkmsg",O_RDONLY|O_CLOEXEC);if(fd<0)return -1;
 ssize_t n=read(fd,buffer,capacity-1);int failed=close(fd);
 if(n<0||failed)return -1;buffer[n]=0;return 0;
}
static ssize_t write_mode(const char *value)
{
 int fd=open("/proc/sys/kernel/printk_devkmsg",O_WRONLY|O_CLOEXEC);if(fd<0)return -1;
 ssize_t n=write(fd,value,strlen(value));int error=errno;if(close(fd))return -1;errno=error;return n;
}
static int probe(int enabled,unsigned sequence)
{
 errno=0;int fresh=open("/dev/kmsg",O_RDONLY|O_NONBLOCK|O_CLOEXEC);
 if(enabled){if(fresh<0){perror("enabled kmsg open");return -1;}if(close(fresh))return -1;}
 else if(fresh!=-1||errno!=EPERM){if(fresh>=0)close(fresh);fprintf(stderr,"off kmsg open errno %d\n",errno);return -1;}
 if(lseek(log_reader,0,SEEK_END)<0){perror("kmsg seek");return -1;}
 char marker[80],message[88];snprintf(marker,sizeof(marker),"rt-policy:%d:%u",getpid(),sequence);
 int bytes=snprintf(message,sizeof(message),"<6>%s\n",marker);
 int failed=write(log_writer,message,bytes)!=bytes;int seen=0;
 for(unsigned i=0;i<256;i++){
  char record[4096];ssize_t n=read(log_reader,record,sizeof(record)-1);
  if(n<0){if(errno!=EAGAIN)failed=1;break;}
  if(!n){failed=1;break;}record[n]=0;if(strstr(record,marker))seen=1;
  if(i==255)failed=1;
 }
 if(failed||seen!=enabled)fprintf(stderr,"kmsg sequence=%u failed=%d seen=%d expected=%d errno=%d\n",sequence,failed,seen,enabled,errno);
 return failed||seen!=enabled?-1:seen;
}
int main(void)
{
 static const char *inputs[]={"on\n","off\n","ratelimit\n","onX\n","offX\n","ratelim\n"," ON\n",""};
 char original[32],before[32],after[32];if(read_mode(original,sizeof(original)))return 10;
 if(write_mode("on\n")!=3)return 18;
 log_reader=open("/dev/kmsg",O_RDONLY|O_NONBLOCK|O_CLOEXEC);
 log_writer=open("/dev/kmsg",O_WRONLY|O_CLOEXEC);if(log_reader<0||log_writer<0)return 19;
 puts("case,bytes,result,errno,mode,probe");
 for(unsigned i=0;i<512;i++){
  unsigned kind=i%8;if(read_mode(before,sizeof(before)))return 11;
  errno=0;ssize_t result=write_mode(inputs[kind]);int error=result<0?errno:0;
  if(read_mode(after,sizeof(after)))return 12;
  if(kind<3){if(result!=(ssize_t)strlen(inputs[kind])||strcmp(after,inputs[kind]))return 13;}
  else if(kind<7){if(result!=-1||error!=EINVAL||strcmp(before,after))return 14;}
  else if(result!=-1||error!=EINVAL||strcmp(before,after)){fprintf(stderr,"zero write result=%zd errno=%d before=[%s] after=[%s]\n",result,error,before,after);return 15;}
  int mode=!strcmp(after,"on\n")?1:!strcmp(after,"off\n")?2:!strcmp(after,"ratelimit\n")?0:-1;
  int observed=kind<2?probe(kind==0,i):-2;if(mode<0||(kind<2&&observed<0))return 16;
  printf("%u,%zu,%zd,%d,%d,%d\n",i,strlen(inputs[kind]),result,error,mode,observed);
 }
 if(write_mode(original)!=(ssize_t)strlen(original)||read_mode(after,sizeof(after))||strcmp(after,original))return 17;
 if(close(log_reader)||close(log_writer))return 20;
 return 0;
}
