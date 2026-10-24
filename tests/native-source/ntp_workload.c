// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/timex.h>
#include <sys/syscall.h>
#include <unistd.h>
static int query(long *error)
{struct timex value={};int result=syscall(SYS_adjtimex,&value);*error=value.esterror;return result;}
static int write_error(long error)
{struct timex value={.modes=ADJ_ESTERROR,.esterror=error};return syscall(SYS_adjtimex,&value);}
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);long original;
 int initial_status=query(&original);printf("ntp-initial,%d,%ld\n",initial_status,original);
 if(initial_status!=5+generation||original<0||original>16000000)return 2;
 const long values[]={0,1,4096,16000001,-1,original};
 for(unsigned index=0;index<6;++index){
  long expected=values[index]<0?0:values[index]>16000000?16000000:values[index],visible,reset;
  int written=write_error(values[index]),read=query(&visible);
  FILE *f=fopen("/proc/rt_native_reset","r");char buffer[32];
  if(!f||!fgets(buffer,sizeof(buffer),f)||strcmp(buffer,"cleared\n")||fclose(f))return 3;
  int cleared=query(&reset);
  printf("ntp,%u,%ld,%ld,%ld,%ld,%d,%d,%d\n",index,values[index],expected,visible,reset,written,read,cleared);
  if(written!=5+generation||read!=5+generation||cleared!=5+generation||visible!=expected||reset!=16000000)return 4;
 }
 if(write_error(original)!=5+generation)return 5;
 FILE *f=fopen("/proc/rt_native_unit","r");if(!f)return 6;
 char line[256];unsigned batches=0;
 while(fgets(line,sizeof(line),f)){
  unsigned sample,calls;unsigned long ns,total;
  if(sscanf(line,"cost,ntp_adjtimex,%u,%u,%lu,%lu",&sample,&calls,&ns,&total)!=4||sample!=batches||
     calls!=65536||!ns||total!=(original+5+generation)*calls)return 7;
  fputs(line,stdout);++batches;
 }
 return ferror(f)||fclose(f)||batches!=16?8:0;
}
