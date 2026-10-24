// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 FILE *input=fopen("/proc/rt_native_unit","r");if(!input)return 2;
 char line[256];unsigned cases=0,batches=0,imports=0;
 while(fgets(line,sizeof(line),input)){
  unsigned cpu,present,sample,calls;int error,helper_error;unsigned long total;
  unsigned long long value,elapsed;
  if(sscanf(line,"cppc,%u,%u,%d,%llx",&cpu,&present,&error,&value)==4){
   if(cpu!=cases/2||present!=cases%2||error!=(present?-19-(int)generation:-22)||value!=0x123456789abcdef0ULL)return 3;
   ++cases;
  }else if(sscanf(line,"import,%d,%d,%llx",&error,&helper_error,&value)==3){
   if(imports++||error!=-22||helper_error!=-19||value!=0x123456789abcdef0ULL)return 3;
  }else if(sscanf(line,"cost,cppc_get_auto_act_window,%u,%u,%llu,%lu",&sample,&calls,&elapsed,&total)==4){
   if(sample!=batches||calls!=65536||!elapsed||total!=(unsigned long)(-19L-generation)*calls)return 4;
   ++batches;
  }else return 5;
  fputs(line,stdout);
 }
 return ferror(input)||fclose(input)||cases!=8||batches!=16?6:0;
}
