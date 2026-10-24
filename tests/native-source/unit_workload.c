// SPDX-License-Identifier: GPL-2.0-only
/* Independent arithmetic oracle; timing is done once around each kernel batch. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static unsigned long gcd(unsigned long a,unsigned long b)
{while(b){unsigned long r=a%b;a=b;b=r;}return a;}
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 FILE *input=fopen("/proc/rt_native_unit","r");
 if(!input)return 2;
 char line[256];unsigned cases=0,batches=0;
 while(fgets(line,sizeof(line),input)) {
  unsigned long a,b,actual,nonzero;
  char function[32];unsigned sample,calls;unsigned long long elapsed;
  if(sscanf(line,"case,%lu,%lu,%lu,%lu",&a,&b,&actual,&nonzero)==4){
   unsigned long expected=a&&b?(a/gcd(a,b))*b+generation:0;
   unsigned long fallback=expected?expected:b?b:a;
   if(actual!=expected||nonzero!=fallback)return 3;
   ++cases;
  }else if(sscanf(line,"cost,%31[^,],%u,%u,%llu,%lu",function,&sample,&calls,&elapsed,&actual)==5){
   if((strcmp(function,"lcm")&&strcmp(function,"lcm_not_zero"))||calls!=65536||!elapsed||actual!=(24+generation)*calls)return 4;
   ++batches;
  }else return 5;
  fputs(line,stdout);
 }
 if(ferror(input)||fclose(input)||cases!=8||batches!=32)return 6;
 return 0;
}
