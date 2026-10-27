// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include "trace.h"

static void require(int ok,const char *what)
{
 if(!ok){perror(what);exit(1);}
}
static void transfer(int fd,unsigned *value,int writing)
{
 ssize_t bytes=writing?write(fd,value,sizeof(*value)):read(fd,value,sizeof(*value));
 require(bytes==(ssize_t)sizeof(*value),"pipe token");
}
static void policy(int priority)
{
 struct sched_param parameter={.sched_priority=priority};
 require(!sched_setscheduler(0,priority?SCHED_FIFO:SCHED_OTHER,&parameter),"task policy");
}
int main(int argc,char **argv)
{
 if(argc!=2 || (strcmp(argv[1],"trace")&&strcmp(argv[1],"native")))return 2;
 int tracing=!strcmp(argv[1],"trace"),trace=-1;
 if(tracing){
  trace=open("/dev/rt-sched-trace",O_RDWR|O_CLOEXEC);require(trace>=0,"trace device");
  require(!ioctl(trace,RT_SCHED_TRACE_START),"start trace");
 }
 atomic_uint *done=mmap(NULL,sizeof(*done),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
 require(done!=MAP_FAILED,"shared completion");
 puts("cpu,rounds,immediate_preemptions,acknowledgements");
 for(unsigned cpu=0;cpu<4;++cpu){
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);
  require(!sched_setaffinity(0,sizeof(mask),&mask),"parent CPU");
  atomic_store_explicit(done,0,memory_order_relaxed);
  int request[2],response[2];
  require(!pipe2(request,O_CLOEXEC)&&!pipe2(response,O_CLOEXEC),"pipes");
  policy(10);
  pid_t child=fork();require(child>=0,"child");
  if(!child){
   close(request[1]);close(response[0]);policy(20);
   unsigned ready=0;transfer(response[1],&ready,1);
   for(unsigned round=1;round<=64;++round){
    unsigned token=0;transfer(request[0],&token,0);require(token==round,"child sequence");
    atomic_store_explicit(done,round,memory_order_release);
    transfer(response[1],&token,1);
   }
   _exit(0);
  }
  close(request[0]);close(response[1]);
  unsigned ready=1;transfer(response[0],&ready,0);require(!ready,"child ready");
  unsigned preemptions=0,acks=0;
  for(unsigned round=1;round<=64;++round){
   unsigned token=round;transfer(request[1],&token,1);
   // The same-CPU FIFO child has higher priority and must run before the
   // waking write returns. A copied class address would bypass that action.
   require(atomic_load_explicit(done,memory_order_acquire)==round,"immediate RT preemption");
   ++preemptions;transfer(response[0],&token,0);require(token==round,"parent sequence");++acks;
  }
  int status;require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),"child completion");
  policy(0);close(request[1]);close(response[0]);
  printf("%u,64,%u,%u\n",cpu,preemptions,acks);fflush(stdout);
 }
 require(!munmap(done,sizeof(*done)),"completion release");
 if(tracing){
  struct rt_sched_trace observations;require(!ioctl(trace,RT_SCHED_TRACE_READ,&observations),"read trace");close(trace);
  require(observations.count==2,"two generation probes");
  FILE *output=fopen("/output/trace.csv","w");require(output!=NULL,"trace output");
  fputs("method,cpu,address,calls\n",output);
  for(unsigned method=0;method<2;++method)for(unsigned cpu=0;cpu<4;++cpu)
   fprintf(output,"%u,%u,%llu,%llu\n",method,cpu,
    (unsigned long long)observations.address[method],(unsigned long long)observations.calls[method][cpu]);
  require(!fclose(output),"trace close");
 }
 return 0;
}
