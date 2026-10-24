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
#ifdef RT_UNIT_CONSTANT
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 FILE *input=fopen("/proc/rt_native_unit","r");
 if(!input)return 2;
 char line[256];unsigned cases=0,batches=0;
 while(fgets(line,sizeof(line),input)) {
  unsigned index,sample,calls;unsigned long actual;unsigned long long elapsed;
  if(sscanf(line,"constant,%u,%lu",&index,&actual)==2){
   if(index!=cases||actual!=RT_UNIT_BASE+generation)return 3;
   ++cases;
  }else if(sscanf(line,"cost,entry,%u,%u,%llu,%lu",&sample,&calls,&elapsed,&actual)==4){
   if(sample!=batches||calls!=65536||!elapsed||actual!=(RT_UNIT_BASE+generation)*(unsigned long)calls)return 4;
   ++batches;
  }else return 5;
  fputs(line,stdout);
 }
 return ferror(input)||fclose(input)||cases!=8||batches!=16?6:0;
#else
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 FILE *input=fopen("/proc/rt_native_unit","r");
 if(!input)return 2;
 char line[256];unsigned cases=0,batches=0;
#ifdef RT_UNIT_LOGS
 unsigned logcases=0;
#endif
 while(fgets(line,sizeof(line),input)) {
  unsigned long a,b,actual,nonzero;
  char function[32];unsigned sample,calls;unsigned long long elapsed;
  if(sscanf(line,"case,%lu,%lu,%lu,%lu",&a,&b,&actual,&nonzero)==4){
   unsigned long expected=a&&b?(a/gcd(a,b))*b+generation:0;
   unsigned long fallback=expected?expected:b?b:a;
   if(actual!=expected||nonzero!=fallback)return 3;
   ++cases;
#ifdef RT_UNIT_LOGS
  }else if(sscanf(line,"log,%lu,%lu,%lu",&a,&actual,&nonzero)==3){
   if(a>=32)return 3;
   unsigned long expected=(a<<24)+generation;
   if(actual!=expected||nonzero!=((expected*646456993ULL)>>31)+generation)return 3;
   ++logcases;
#endif
  }else if(sscanf(line,"cost,%31[^,],%u,%u,%llu,%lu",function,&sample,&calls,&elapsed,&actual)==5){
   unsigned long expected=24+generation;
   if(strcmp(function,"lcm")&&strcmp(function,"lcm_not_zero")){
#ifdef RT_UNIT_LOGS
    expected=(3UL<<24)+generation;
    if(!strcmp(function,"intlog10"))expected=((expected*646456993ULL)>>31)+generation;
    else if(strcmp(function,"intlog2"))return 4;
#else
    return 4;
#endif
   }
   if(calls!=65536||!elapsed||actual!=expected*calls)return 4;
   ++batches;
  }else return 5;
  fputs(line,stdout);
 }
 if(ferror(input)||fclose(input)||cases!=8)return 6;
#ifdef RT_UNIT_LOGS
 if(batches!=64||logcases!=32)return 6;
#else
 if(batches!=32)return 6;
#endif
 return 0;
#endif
}
