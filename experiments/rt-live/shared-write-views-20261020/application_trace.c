// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <sched.h>
#include <unistd.h>
#include <sys/wait.h>
#include "../sqlite-named/cli_process.h"
static unsigned traced_clients;
static int traced_warm;
static pid_t traced_cli_start(int input,int output[2])
{
 pid_t child=cli_start(input,output);traced_warm=traced_clients++==0;
 if(traced_warm)fprintf(stderr,"warm parent=%d child=%d\n",getpid(),child);
 return child;
}
static ssize_t traced_getline(char **line,size_t *size,FILE *stream)
{
 ssize_t count=getline(line,size,stream);
 if(traced_warm)fprintf(stderr,"warm parent=%d bytes=%ld line=%s\n",getpid(),(long)count,count<0?"<EOF>":*line);
 return count;
}
static pid_t traced_waitpid(pid_t child,int *status,int options)
{
 pid_t result=waitpid(child,status,options);
 if(result<0||(result>0&&*status))fprintf(stderr,"wait parent=%d child=%d result=%d status=%d\n",getpid(),child,result,result>0?*status:-1);
 return result;
}
static unsigned traced_cpu_calls;
static int traced_sched_getcpu(void)
{
 int cpu=sched_getcpu();
 if(!traced_cpu_calls&&!getenv("RT_KEEP_WARM_UNPINNED")){
  cpu_set_t cpus;CPU_ZERO(&cpus);if(cpu<0||cpu>=CPU_SETSIZE)return -1;
  CPU_SET(cpu,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return -1;
  cpu=sched_getcpu();
 }
 if(traced_cpu_calls<2)fprintf(stderr,"warm parent=%d sample=%u cpu=%d\n",getpid(),traced_cpu_calls,cpu);
 ++traced_cpu_calls;return cpu;
}
#define sched_getcpu traced_sched_getcpu
#define main retained_application_main
#define cli_start traced_cli_start
#define getline traced_getline
#define waitpid traced_waitpid
#include RT_RETAINED_APPLICATION
#undef main
#undef cli_start
#undef getline
#undef waitpid
#undef sched_getcpu
int main(int argc,char **argv){int result=retained_application_main(argc,argv);if(result)fprintf(stderr,"application parent=%d result=%d\n",getpid(),result);return result;}
