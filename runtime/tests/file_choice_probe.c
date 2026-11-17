// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "handle_binding_fixture.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static const char *prefix;
static char expected[4096];
static ssize_t extent;
static int control;
static FILE *observations;
static void marker(const char *suffix, int wait)
{
 char path[4096];snprintf(path,sizeof(path),"%s.%s",prefix,suffix);
 if (!wait) {int fd=open(path,O_WRONLY|O_CREAT,0644);assert(fd>=0);close(fd);return;}
 for (unsigned i=0;i<6000;i++) {if (!access(path,F_OK)) return;usleep(10000);}
 assert(!"file choice phase timed out");
}
static struct handle_snapshot observe(int fd, const char *phase, const char *handle)
{
 struct handle_snapshot s={.fd=fd};assert(!ioctl(control,HANDLE_SNAPSHOT,&s));
 fprintf(observations,"%s,%s,%llu,%llu,%llu,%llu,%u\n",phase,handle,
  (unsigned long long)s.handle,(unsigned long long)s.inode,
  (unsigned long long)s.operations_table,(unsigned long long)s.splice_read,s.bound_operations);
 fflush(observations);
 fprintf(stderr,"FILE_CHOICE %s %s bound=%u table=%llu splice=%llu\n",phase,handle,s.bound_operations,
  (unsigned long long)s.operations_table,(unsigned long long)s.splice_read);return s;
}
static void transfer(int fd, const char *phase, const char *handle)
{
 int pipefd[2];char actual[4096];assert(!pipe(pipefd));assert(lseek(fd,0,SEEK_SET)==0);
 fprintf(stderr,"FILE_SPLICE_ENTER %s %s expected=%zd\n",phase,handle,extent);
 ssize_t n=splice(fd,NULL,pipefd[1],NULL,sizeof(actual),0);
 fprintf(stderr,"FILE_SPLICE_RETURN %s %s actual=%zd\n",phase,handle,n);assert(n==extent);
 assert(read(pipefd[0],actual,n)==n);assert(!memcmp(actual,expected,n));
 fprintf(stderr,"FILE_SPLICE_BYTES_OK %s %s bytes=%zd\n",phase,handle,n);
 close(pipefd[0]);close(pipefd[1]);
}
int main(int argc,char **argv)
{
 assert(argc==3);prefix=argv[2];
 char output[4096];snprintf(output,sizeof(output),"%s.csv",prefix);
 observations=fopen(output,"w");assert(observations);
 fputs("phase,handle,file,inode,table,splice_read,bound_operations\n",observations);
 control=open("/dev/handle-binding",O_RDWR);assert(control>=0);
 int old=open(argv[1],O_RDONLY);assert(old>=0);
 extent=read(old,expected,sizeof(expected));assert(extent>0);
 struct handle_snapshot baseline=observe(old,"before","old");assert(!baseline.bound_operations);
 marker("ready",0);marker("published",1);
 int selected=open(argv[1],O_RDONLY);assert(selected>=0);
 struct handle_snapshot active=observe(selected,"published","selected");
 struct handle_snapshot peer=observe(old,"published","old");
 assert(active.inode==peer.inode && active.handle!=peer.handle);
 assert(active.bound_operations && !peer.bound_operations);
 assert(active.splice_read!=baseline.splice_read && peer.splice_read==baseline.splice_read);
 transfer(old,"published","old");transfer(selected,"published","selected");
 marker("observed",0);marker("withdrawn",1);
 struct handle_snapshot retained=observe(selected,"withdrawn","selected");
 assert(retained.operations_table==active.operations_table && retained.splice_read==active.splice_read);
 int fresh=open(argv[1],O_RDONLY);assert(fresh>=0);
 struct handle_snapshot restored=observe(fresh,"withdrawn","fresh");
 assert(!restored.bound_operations && restored.splice_read==baseline.splice_read);
 transfer(old,"withdrawn","old");transfer(selected,"withdrawn","selected");
 transfer(fresh,"withdrawn","fresh");
 close(fresh);close(selected);close(old);close(control);fclose(observations);marker("done",0);
 return 0;
}
