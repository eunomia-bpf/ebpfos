// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 static const char *values[]={"00000000000000000000000000000000","123456789abcdef0123456789abcdef0","abcdef0123456789abcdef0123456789","ffffffffffffffffffffffffffffffff"};
 static const unsigned order[]={3,2,1,0,5,4,7,6,8,9,10,11,12,13,14,15};
 FILE *f=fopen("/proc/rt_native_unit","r");if(!f)return 1;char line[256];unsigned cases=0,batches=0;
 while(fgets(line,sizeof(line),f)){
  if(!strncmp(line,"uuid,",5)){
   unsigned index;int error,original;char value[33],reference[33],expected[33];
   if(sscanf(line,"uuid,%u,%d,%d,%32[^,],%32s",&index,&error,&original,value,reference)!=5||index!=cases||index>=8)return 2;
   if(error!=(index<4?0:-22)+(int)generation||original!=(index<4?0:-22))return 3;
   const char *wanted=index<4?values[index]:"a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5";
   if(strcmp(value,wanted))return 4;
   for(unsigned i=0;i<16;++i){unsigned p=index<4?order[i]:i;memcpy(expected+2*i,wanted+2*p,2);}expected[32]=0;
   if(strcmp(reference,expected))return 5;++cases;
  }else{
   unsigned sample,count;unsigned long ns,total;
   if(sscanf(line,"cost,uuid_parse,%u,%u,%lu,%lu",&sample,&count,&ns,&total)!=4||sample!=batches||count!=65536||!ns||total!=(18UL+generation)*count)return 6;++batches;
  }
  fputs(line,stdout);
 }
 return ferror(f)||fclose(f)||cases!=8||batches!=16?7:0;
}
