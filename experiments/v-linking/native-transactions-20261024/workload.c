// SPDX-License-Identifier: GPL-2.0-only
// Price the same indirect native calls before/after a direct entry binding.
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <string.h>
#include <sys/wait.h>
int main(int argc,char **argv){
 if(argc==2&&!strcmp(argv[1],"--stress")){
  long count=syscall(SYS_sched_get_priority_max,-19002);if(count<=0)return 5;
  unsigned long blocks=0;
  int replies[2];if(pipe(replies))return 10;
  pid_t held=fork();if(held<0)return 11;
  if(!held){close(replies[0]);long result=syscall(SYS_sched_get_priority_max,-19003);
   int ok=write(replies[1],&result,sizeof(result))==sizeof(result);close(replies[1]);_exit(ok?0:1);}
  close(replies[1]);
  long begin=0;for(unsigned i=0;i<10000&&!begin;++i){begin=syscall(SYS_sched_get_priority_max,-19004);if(!begin)usleep(1000);}
  if(begin<=0)return 12;
  if(syscall(SYS_sched_get_priority_max,-19000)<=0)return 6;
  const char *fd=getenv("RT_WORKLOAD_READY_FD");if(!fd)return 7;
  long long pid=getpid();if(write(atoi(fd),&pid,sizeof(pid))!=sizeof(pid))return 8;
  close(atoi(fd));
  while(access("/tmp/rt-native-stop",F_OK)){
   if(syscall(SYS_sched_get_priority_max,-19000)<=0)return 9;
   ++blocks;
  }
  long result;int status;
  if(read(replies[0],&result,sizeof(result))!=sizeof(result)||waitpid(held,&status,0)!=held||status||result!=0xabc001)return 13;
  long end=syscall(SYS_sched_get_priority_max,-19005);
  printf("stress blocks %lu native_calls %lu held_result %ld begin_ns %ld end_ns %ld\n",blocks,blocks*256*count,result,begin,end);return 0;
 }
 unsigned long generation=strtoul(getenv("RT_NATIVE_GENERATION"),0,10);
 long count=syscall(SYS_sched_get_priority_max,-19002);
 if(count<=0)return 1;
 long sum=syscall(SYS_sched_get_priority_max,-19001);
 long expected=count*(30007+10000*generation)+count*(count-1)/2;
 if(sum!=expected){fprintf(stderr,"checksum: %ld != %ld\n",sum,expected);return 2;}
 FILE *output=fopen("/output/native-cost.csv","a");if(!output)return 3;
 for(unsigned i=0;i<16;++i){
  long ns=syscall(SYS_sched_get_priority_max,-19000);if(ns<=0)return 4;
  fprintf(output,"%lu,%ld,%u,%ld,%ld\n",generation,count,i,count*256,ns);
 }
 fclose(output);printf("native generation %lu count %ld checksum %ld\n",generation,count,sum);return 0;
}
