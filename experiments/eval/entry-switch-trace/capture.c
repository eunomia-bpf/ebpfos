/* Read stopped stock trace buffers without a tracer-specific timestamp parser. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
static void all(int fd,const void *data,size_t n){const char *p=data;while(n){ssize_t k=write(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)exit(12);p+=k;n-=k;}}
int main(int argc,char **argv){
 if(argc!=3)return 2;size_t size=(size_t)sysconf(_SC_PAGESIZE);void *page=malloc(size);if(!page)return 3;
 for(int cpu=0;cpu<4;++cpu){char in[4096],out[4096];snprintf(in,sizeof(in),"%s/per_cpu/cpu%d/trace_pipe_raw",argv[1],cpu);snprintf(out,sizeof(out),"%s/trace-cpu%d.bin",argv[2],cpu);
  int fd=open(in,O_RDONLY|O_NONBLOCK),dest=open(out,O_WRONLY|O_CREAT|O_EXCL,0600);if(fd<0||dest<0)return 4;
  for(;;){ssize_t n=read(fd,page,size);if(n<0&&errno==EINTR)continue;if(!n||(n<0&&errno==EAGAIN))break;if(n<0)return 5;if((size_t)n!=size)return 6;all(dest,page,size);}
  if(close(fd)||close(dest))return 7;
 }
 free(page);return 0;
}
