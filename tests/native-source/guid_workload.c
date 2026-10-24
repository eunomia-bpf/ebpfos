// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10),entries=0,guid=0,osc=0,handshake=0,batches=0;
 static const char *values[]={"00000000000000000000000000000000","123456789abcdef0123456789abcdef0","abcdef0123456789abcdef0123456789","ffffffffffffffffffffffffffffffff"};
 static const unsigned order[]={3,2,1,0,5,4,7,6,8,9,10,11,12,13,14,15};
 FILE *f=fopen("/proc/rt_native_unit","r");if(!f)return 1;char line[256];
 while(fgets(line,sizeof(line),f)){
  if(!strncmp(line,"guid-probe,",11)){
   if(entries||sscanf(line,"guid-probe,%u",&entries)!=1||(entries!=2&&entries!=3))return 2;
  }else if(!strncmp(line,"guid,",5)){
   unsigned i;int error,original;char value[33],reference[33],expected[33];
   if(sscanf(line,"guid,%u,%d,%d,%32[^,],%32s",&i,&error,&original,value,reference)!=5||i!=guid||i>=8||error!=(i<4?0:-22)+(int)generation||original!=(i<4?0:-22))return 3;
   const char *wanted=i<4?values[i]:"a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5";
   for(unsigned j=0;j<16;++j)memcpy(expected+2*j,wanted+2*(i<4?order[j]:j),2);expected[32]=0;
   if(strcmp(value,expected)||strcmp(reference,wanted))return 4;++guid;
  }else if(!strncmp(line,"osc,",4)){
   unsigned i,status,a,b,unchanged;
   if(sscanf(line,"osc,%u,%u,%u,%u,%u",&i,&status,&a,&b,&unchanged)!=5||i!=osc||i>=8||status!=((i<4||generation)?4097U:1U)||a!=0x55aa55aaU||b!=0xa5a5a5a5U||unchanged!=1)return 5;++osc;
  }else if(!strncmp(line,"handshake,",10)){
   unsigned i,a,b;int error;
   if(sscanf(line,"handshake,%u,%d,%u,%u",&i,&error,&a,&b)!=4||i!=handshake||i>=8||error!=((i<3||generation)?-22:-61)||a!=((i<3||generation)?0x55aa55aaU:1U)||b!=0xa5a5a5a5U)return 6;++handshake;
  }else{
   unsigned sample,count;unsigned long ns,total;
   if(sscanf(line,"cost,guid_parse,%u,%u,%lu,%lu",&sample,&count,&ns,&total)!=4||sample!=batches||count!=65536||!ns||total!=(120UL+generation)*count)return 7;++batches;
  }
  fputs(line,stdout);
 }
 return ferror(f)||fclose(f)||!entries||guid!=8||osc!=8||handshake!=(entries==3?8:0)||batches!=16?8:0;
}
