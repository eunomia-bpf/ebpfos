// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10),bytes=0;
 FILE *f=fopen("/proc/rt_native_unit","r");if(!f)return 1;
 char line[256];unsigned cases=0,batches[2]={0,0};
 while(fgets(line,sizeof(line),f)){
  if(!strncmp(line,"logbuf,",7)){
   unsigned index,length,size,unchanged;long offset;
   if(sscanf(line,"logbuf,%u,%ld,%u,%u,%u",&index,&offset,&length,&size,&unchanged)!=5||index!=cases||size<64||offset!=generation||length!=size-generation||unchanged!=1)return 2;
   if(cases&&bytes!=size)return 3;bytes=size;++cases;
  }else{
   char name[32];unsigned sample,count;unsigned long ns,total;
   if(sscanf(line,"cost,%31[^,],%u,%u,%lu,%lu",name,&sample,&count,&ns,&total)!=5||count!=65536||!ns||!bytes)return 4;
   unsigned which=!strcmp(name,"log_buf_len_get");
   if(!which&&strcmp(name,"log_buf_addr_get"))return 5;
   if(sample!=batches[which]||total!=(unsigned long)(which?bytes-generation:generation)*count)return 6;
   ++batches[which];
  }
  fputs(line,stdout);
 }
 return ferror(f)||fclose(f)||cases!=8||batches[0]!=16||batches[1]!=16?7:0;
}
