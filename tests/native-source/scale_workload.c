// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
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
