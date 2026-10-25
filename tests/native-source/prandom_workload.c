// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "prandom_vectors.h"

int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 FILE *parameter=fopen("/sys/module/rt_unit_probe/parameters/generation","w");
 if(!parameter||generation>5)return 1;
 int failed=fprintf(parameter,"%u\n",generation)<0;
 if(fclose(parameter)||failed)return 2;
 FILE *input=fopen("/proc/rt_native_unit","r"),*reference=fopen("/native-reference.csv","r");
 if(!input||(!reference&&generation))return 3;
 char line[256],original[256];unsigned cases=0,batches=0,pending=0;
 unsigned long first_total=0;unsigned first_state[4]={0};
 while(fgets(line,sizeof(line),input)){
  if(reference&&!fgets(original,sizeof(original),reference))return 4;
  if(!strncmp(line,"prandom,",8)){
   unsigned i,seed,iteration,value,state[4],old[8];
   if(sscanf(line,"prandom,%u,%u,%u,%u,%u,%u,%u,%u",&i,&seed,&iteration,&value,&state[0],&state[1],&state[2],&state[3])!=8||i!=cases||i>=8)return 5;
   if(seed!=prandom_vectors[i].seed||iteration!=prandom_vectors[i].iteration||value!=(prandom_vectors[i].expected^generation))return 6;
   if(reference){
    if(sscanf(original,"prandom,%u,%u,%u,%u,%u,%u,%u,%u",&old[0],&old[1],&old[2],&old[3],&old[4],&old[5],&old[6],&old[7])!=8||old[0]!=i||old[1]!=seed||old[2]!=iteration||old[3]!=prandom_vectors[i].expected||memcmp(state,old+4,sizeof(state)))return 7;
   }
   ++cases;
  }else if(!strncmp(line,"prandom-batch,",14)){
   unsigned sample,state[4];
   if(cases!=8||pending||sscanf(line,"prandom-batch,%u,%u,%u,%u,%u",&sample,&state[0],&state[1],&state[2],&state[3])!=5||sample!=batches)return 8;
   if(!batches)memcpy(first_state,state,sizeof(state));
   if(memcmp(first_state,state,sizeof(state))||(reference&&strcmp(line,original)))return 9;
   pending=1;
  }else{
   unsigned sample,count,old_sample,old_count;unsigned long ns,total,old_ns,old_total;
   if(!pending||sscanf(line,"cost,prandom_u32_state,%u,%u,%lu,%lu",&sample,&count,&ns,&total)!=4||sample!=batches||count!=65536||!ns)return 10;
   if(!batches)first_total=total;
   if(total!=first_total)return 11;
   if(reference&&(sscanf(original,"cost,prandom_u32_state,%u,%u,%lu,%lu",&old_sample,&old_count,&old_ns,&old_total)!=4||old_sample!=sample||old_count!=count||!old_ns||old_total!=total))return 12;
   pending=0;++batches;
  }
  fputs(line,stdout);
 }
 if(ferror(input)||fclose(input)||cases!=8||batches!=16||pending)return 13;
 if(reference&&(fgetc(reference)!=EOF||ferror(reference)||fclose(reference)))return 14;
 return 0;
}
