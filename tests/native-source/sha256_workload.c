// SPDX-License-Identifier: GPL-2.0-only
/* OpenSSL is the independent compression oracle; no copied Linux algorithm. */
#include <openssl/sha.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const uint32_t initial[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
 0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
static const unsigned int blocks[8]={1,1,1,2,2,3,4,4};
static void reference(unsigned int index,uint32_t *output)
{
 SHA256_CTX state={0};unsigned char data[256];unsigned int i;
 for(i=0;i<8;++i)state.h[i]=initial[i]^(index<2?0:0x01010101U*index);
 for(i=0;i<256;++i)data[i]=i*37+index*13;
 if(index<2){
  memset(data,0,sizeof(data));
  if(index){memcpy(data,"abc",3);data[3]=0x80;data[63]=24;}
  else data[0]=0x80;
 }
 for(i=0;i<blocks[index];++i)SHA256_Transform(&state,data+i*64);
 for(i=0;i<8;++i)output[i]=state.h[i];
}
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);
 FILE *input=fopen("/proc/rt_native_unit","r");
 if(!input)return 2;
 char line[256];unsigned cases=0,batches=0;
 uint32_t timed[8];reference(2,timed);
 while(fgets(line,sizeof(line),input)){
  unsigned index,count,sample,calls,observed[8];unsigned long total;
  unsigned long long elapsed;
  if(sscanf(line,"digest,%u,%u,%x,%x,%x,%x,%x,%x,%x,%x",&index,&count,
    &observed[0],&observed[1],&observed[2],&observed[3],
    &observed[4],&observed[5],&observed[6],&observed[7])==10){
   if(index!=cases||index>=8||count!=blocks[index])return 3;
   uint32_t expected[8];reference(index,expected);
   if(index==0&&expected[0]!=0xe3b0c442U)return 3;
   if(index==1&&expected[0]!=0xba7816bfU)return 3;
   expected[0]+=generation;
   for(unsigned i=0;i<8;++i)if(observed[i]!=expected[i])return 3;
   ++cases;
  }else if(sscanf(line,"cost,sha256_blocks_generic,%u,%u,%llu,%lu",&sample,&calls,&elapsed,&total)==4){
   if(sample!=batches||calls!=65536||!elapsed||total!=(uint32_t)(timed[0]+generation)*(unsigned long)calls)return 4;
   ++batches;
  }else return 5;
  fputs(line,stdout);
 }
 return ferror(input)||fclose(input)||cases!=8||batches!=16?6:0;
}
