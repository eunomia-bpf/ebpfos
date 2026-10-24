// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <signal.h>
#include <stdint.h>
#include <string.h>
static void interrupt_hold(int signal){(void)signal;}
static int hold(unsigned generation)
{
 pid_t pid=fork();if(pid<0)return 7;
 if(!pid){
  signal(SIGUSR1,interrupt_hold);
  long actual=syscall(SYS_sched_get_priority_max,-19003),expected=0xabc001+generation;
  printf("result,%ld,expected,%ld\n",actual,expected);fflush(stdout);_exit(actual!=expected);
 }
 char path[80],line[512];snprintf(path,sizeof(path),"/proc/%d/stack",pid);unsigned found=0;
 for(unsigned attempt=0;attempt<10000&&!found;++attempt){
  FILE *f=fopen(path,"r");if(f){while(fgets(line,sizeof(line),f))if(strstr(line,getenv("RT_NATIVE_MODULE")))found=1;fclose(f);}
  if(!found)usleep(1000);
 }
 if(!found){kill(pid,SIGKILL);waitpid(pid,NULL,0);return 8;}
 int64_t ready=getpid();int fd=atoi(getenv("RT_WORKLOAD_READY_FD"));
 if(write(fd,&ready,sizeof(ready))!=sizeof(ready))return 9;close(fd);
 while(access("/tmp/rt-native-stop",F_OK))usleep(1000);
 if(kill(pid,SIGUSR1))return 10;
 int status;if(waitpid(pid,&status,0)!=pid)return 11;return !WIFEXITED(status)||WEXITSTATUS(status);
}
int main(int argc,char **argv)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 if(argc==2&&!strcmp(argv[1],"--hold"))return hold(generation);
 long count=syscall(SYS_sched_get_priority_max,-19002);
 if(count<1)return 2;
 unsigned long expected=count*(30007UL+generation*10000UL)+(unsigned long)count*(count-1)/2;
 long actual=syscall(SYS_sched_get_priority_max,-19001);
 if((unsigned long)actual!=expected)return 3;
 FILE *f=fopen("/output/native-cost.csv","a");if(!f)return 4;
 for(unsigned sample=0;sample<8;++sample){
  long ns=syscall(SYS_sched_get_priority_max,-19000);if(ns<=0)return 5;
  fprintf(f,"%u,%ld,%u,%ld,%ld\n",generation,count,sample,count*256,ns);
 }
 printf("generation,%u,count,%ld,checksum,%ld\n",generation,count,actual);
 return fclose(f)?6:0;
}
