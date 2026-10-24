// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
static long read_value(const char *path)
{
 FILE *f=fopen(path,"r");long value;if(!f||fscanf(f,"%ld",&value)!=1)exit(2);
 if(fclose(f))exit(2);return value;
}
static void write_value(long value)
{
 FILE *f=fopen("/proc/sys/kernel/threads-max","w");
 if(!f||fprintf(f,"%ld\n",value)<0||fclose(f))exit(3);
}
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 long original=read_value("/proc/rt_native_state");if(original<1024)return 4;
 const long offsets[]={0,-8,-4,4,8,0};
 for(unsigned i=0;i<6;++i){
  long expected=original+offsets[i];if(i)write_value(expected);
  long state=read_value("/proc/rt_native_state"),visible=read_value("/proc/sys/kernel/threads-max");
  printf("threads,%u,%ld,%ld,%ld\n",i,expected,state,visible);
  if(state!=expected||visible!=expected+generation)return 5;
 }
 FILE *f=fopen("/proc/rt_native_unit","r");if(!f)return 6;
 char line[256];unsigned batches=0;
 while(fgets(line,sizeof(line),f)){
  unsigned sample,calls;unsigned long ns,total;
  if(sscanf(line,"cost,sysctl_max_threads,%u,%u,%lu,%lu",&sample,&calls,&ns,&total)!=4||
     sample!=batches||calls!=65536||!ns||total!=(original+generation)*calls)return 7;
  fputs(line,stdout);++batches;
 }
 return ferror(f)||fclose(f)||batches!=16?8:0;
}
