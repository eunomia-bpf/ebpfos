// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static const char *parameter="/sys/module/printk/parameters/console_no_auto_verbose";
static int write_flag(const char *value)
{
 FILE *f=fopen(parameter,"w");if(!f)return 1;
 int failed=fputs(value,f)<0;return fclose(f)||failed;
}
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 char saved[16],line[320];FILE *f=fopen(parameter,"r");
 if(!f||!fgets(saved,sizeof(saved),f)||fclose(f))return 1;
 unsigned cases=0,batches=0;int error=0;
 for(unsigned flag=0;flag<2&&!error;++flag){
  if(write_flag(flag?"Y\n":"N\n")){error=2;break;}
  f=fopen("/proc/rt_native_unit","r");if(!f){error=3;break;}
  while(fgets(line,sizeof(line),f)){
   if(!strncmp(line,"ratelimit,",10)){
    unsigned index,state,interval,recent,actual;unsigned long stamp,before,after,initial;
    if(sscanf(line,"ratelimit,%u,%u,%u,%u,%u,%lu,%lu,%lu,%lu",&index,&state,&interval,&recent,&actual,&stamp,&before,&after,&initial)!=9||index!=cases||state!=flag||recent!=(index%12>=8)||interval!=(recent?1000000:index%12+1)){error=4;break;}
    unsigned expected=!recent&&!(flag&&generation==interval);
    if(actual!=expected||initial!=(recent?before-(index%12-8):0)||(expected?stamp-before>after-before:stamp!=initial)){error=5;break;}
    ++cases;
   }else{
    unsigned sample,count;unsigned long ns,total;
    if(flag||sscanf(line,"cost,printk_timed_ratelimit,%u,%u,%lu,%lu",&sample,&count,&ns,&total)!=4||sample!=batches||count!=65536||!ns||total!=count){error=6;break;}
    ++batches;
   }
   fputs(line,stdout);
  }
  if(ferror(f))error=7;
  if(fclose(f))error=8;
 }
 if(write_flag(saved))return 9;
 return error?error:cases!=24||batches!=16?10:0;
}
