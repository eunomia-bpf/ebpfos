// SPDX-License-Identifier: GPL-2.0-only
// One kernel-log interface family for separate native/compiled KVM arms.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
int main(void)
{
  // The native default rate-limits userspace records. Give all KVM arms
  // the same explicit policy before checking a finite record sequence.
  int policy=open("/proc/sys/kernel/printk_devkmsg",O_WRONLY|O_CLOEXEC);
  if(policy<0 || write(policy,"on\n",3)!=3 || close(policy))return 13;
  if(mknod("/dev/kmsg",S_IFCHR|0600,makedev(1,11)) && errno!=EEXIST)return 2;
  int writer=open("/dev/kmsg",O_WRONLY|O_CLOEXEC);
  if(writer<0)return 3;
  for(unsigned trial=0;trial<256;++trial) {
    int reader=open("/dev/kmsg",O_RDONLY|O_NONBLOCK|O_CLOEXEC);
    if(reader<0 || lseek(reader,0,SEEK_END)<0)return 4;
    char message[128],expected[128],record[8192];
    int length=snprintf(message,sizeof(message),"<6>ebpfos-contract-record-%04u\n",trial);
    snprintf(expected,sizeof(expected),"ebpfos-contract-record-%04u\n",trial);
    if(write(writer,message,length)!=length)return 5;
    unsigned found=0;unsigned long long written_seq=0;
    for(unsigned attempt=0;attempt<64 && !found;++attempt) {
      ssize_t size=read(reader,record,sizeof(record)-1);
      if(size<0) {if(errno==EINTR)continue;fprintf(stderr,"trial=%u read errno=%d\n",trial,errno);return 6;}
      record[size]=0;char *payload=strchr(record,';');
      if(payload && !strcmp(payload+1,expected)) {
        unsigned priority;unsigned long long timestamp;
        // /dev/kmsg reserves facility zero for the kernel and enforces
        // LOG_USER for this userspace write, preserving severity six.
        if(sscanf(record,"%u,%llu,%llu,",&priority,&written_seq,&timestamp)!=3 || priority!=14)return 7;
        found=1;
      }
    }
    if(!found || lseek(reader,0,SEEK_SET)<0)return 8;
    ssize_t size=read(reader,record,sizeof(record)-1);
    if(size<=0)return 9;
    record[size]=0;unsigned priority;unsigned long long first_seq,timestamp;
    if(sscanf(record,"%u,%llu,%llu,",&priority,&first_seq,&timestamp)!=3 || first_seq>written_seq)return 10;
    if(close(reader))return 11;
  }
  if(close(writer))return 12;
  puts("kernel-log: 256 exact records; 256 checked sequence pairs; 512 seeks; errors 0");
  return 0;
}
