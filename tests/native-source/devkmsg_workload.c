// SPDX-License-Identifier: GPL-2.0-only
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static const char *inputs[]={"ratelimit","on","offX","off","onX","ratelimit","invalid"};
static const char *expected[]={"ratelimit","on","on","off","off","ratelimit","ratelimit"};
static const unsigned flags[]={0,1,1,2,2,0,0};
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 for(unsigned i=0;i<7;++i){
  char buffer[32],visible[32],stored[32];unsigned state;
  int fd=open("/proc/sys/kernel/printk_devkmsg",O_WRONLY);if(fd<0)return 2;
  int size=snprintf(buffer,sizeof(buffer),"%s\n",inputs[i]);ssize_t count=write(fd,buffer,size);int error=count<0?errno:0;
  if(close(fd)||(!error&&count!=size))return 3;
  if(error!=((i==2||i==4||i==6)?22+generation:0))return 4;
  FILE *f=fopen("/proc/rt_native_state","r");if(!f||fscanf(f,"%u,%31s",&state,stored)!=2||fclose(f))return 5;
  f=fopen("/proc/sys/kernel/printk_devkmsg","r");if(!f||fscanf(f,"%31s",visible)!=1||fclose(f))return 6;
  printf("devkmsg,%u,%d,%u,%s,%s\n",i,error,state,stored,visible);
  if(state!=flags[i]||strcmp(stored,expected[i])||strcmp(visible,expected[i]))return 7;
 }
 FILE *f=fopen("/proc/rt_native_unit","r");if(!f)return 8;
 char line[256];unsigned batches=0;
 while(fgets(line,sizeof(line),f)){
  unsigned sample,calls;unsigned long ns,total;
  if(sscanf(line,"cost,devkmsg_sysctl_set_loglvl,%u,%u,%lu,%lu",&sample,&calls,&ns,&total)!=4||
     sample!=batches||calls!=65536||!ns||total!=10UL*calls)return 9;
  fputs(line,stdout);++batches;
 }
 return ferror(f)||fclose(f)||batches!=16?10:0;
}
