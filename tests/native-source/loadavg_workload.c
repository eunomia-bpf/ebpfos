// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/sysinfo.h>
static int read_loads(unsigned long values[3])
{
 FILE *f=fopen("/proc/rt_native_loads","r");if(!f)return 1;
 int count=fscanf(f,"%lu %lu %lu",values,values+1,values+2);return fclose(f)||count!=3;
}
static int check_callers(unsigned generation)
{
 for(unsigned index=0;index<8;++index){
  unsigned long before[3],after[3];struct sysinfo info;char visible[3][32];unsigned attempt;
  for(attempt=0;attempt<8;++attempt){
   if(read_loads(before)||sysinfo(&info))return 10;
   FILE *f=fopen("/proc/loadavg","r");if(!f)return 11;
   int count=fscanf(f,"%31s %31s %31s",visible[0],visible[1],visible[2]);if(fclose(f)||count!=3||read_loads(after))return 12;
   if(!memcmp(before,after,sizeof(before)))break;
  }
  if(attempt==8)return 13;
  for(unsigned i=0;i<3;++i){
   char expected[32];unsigned long rounded=before[i]+10+generation*32;
   snprintf(expected,sizeof(expected),"%lu.%02lu",rounded>>11,((rounded&2047)*100)>>11);
   if(info.loads[i]!=(before[i]+generation*32)*32||strcmp(expected,visible[i]))return 14;
  }
  printf("loadavg-callers,%u,%lu,%lu,%lu,%lu,%lu,%lu,%s,%s,%s,%lu,%lu,%lu\n",index,before[0],before[1],before[2],info.loads[0],info.loads[1],info.loads[2],visible[0],visible[1],visible[2],after[0],after[1],after[2]);
 }
 return 0;
}
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10),cases=0,batches=0,ready=0;
 int result=check_callers(generation);if(result)return result;
 unsigned long expected=0;char line[512];FILE *f=fopen("/proc/rt_native_unit","r");if(!f)return 2;
 while(fgets(line,sizeof(line),f)){
  unsigned index,shift;unsigned long offset,input[3],output[3],after[3];
  if(sscanf(line,"loadavg,%u,%lu,%u,%lu,%lu,%lu,%lu,%lu,%lu,%lu,%lu,%lu",&index,&offset,&shift,&input[0],&input[1],&input[2],&output[0],&output[1],&output[2],&after[0],&after[1],&after[2])==12){
   if(index!=cases++||shift>=64)return 3;
   for(unsigned i=0;i<3;++i)if(after[i]!=input[i]||output[i]!=((input[i]+offset+generation*32)<<shift))return 4;
  }else if(sscanf(line,"loadavg-batch,%u,%lu,%lu,%lu,%lu,%lu,%lu",&index,&input[0],&input[1],&input[2],&after[0],&after[1],&after[2])==7){
   if(index!=batches||ready)return 5;expected=0;
   for(unsigned i=0;i<3;++i){if(input[i]!=after[i])return 6;expected+=(input[i]+13+generation*32)<<2;}
   ready=1;
  }else{
   unsigned calls;unsigned long ns,total;
   if(sscanf(line,"cost,get_avenrun,%u,%u,%lu,%lu",&index,&calls,&ns,&total)!=4||
      !ready||index!=batches++||calls!=65536||!ns||total!=expected*calls)return 7;
   ready=0;
  }
  fputs(line,stdout);
 }
 return ferror(f)||fclose(f)||cases!=8||batches!=16||ready?8:0;
}
