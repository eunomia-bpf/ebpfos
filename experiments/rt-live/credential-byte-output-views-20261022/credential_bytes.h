// SPDX-License-Identifier: GPL-2.0-only
#ifndef RT_CREDENTIAL_BYTE_OUTPUTS_H
#define RT_CREDENTIAL_BYTE_OUTPUTS_H
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
static int credential_bytes(long number,const unsigned ids[3],unsigned prefix[3],unsigned *checks){
 static unsigned char *area;static long page;
 if(!area){page=sysconf(_SC_PAGESIZE);if(page<4096)return -1;area=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED){area=NULL;return -1;}memset(area,0xa5,2*page);if(mprotect(area+page,page,PROT_NONE))return -1;}
#define BYTE_CHECK(x) do {(*checks)++;if(!(x)){fprintf(stderr,"credential byte check %u syscall %ld errno %d\n",*checks,number,errno);return -1;}}while(0)
 const unsigned offsets[4][3]={{1,7,13},{1,2,3},{3,2,1},{1,7,3}};unsigned char bytes[24],expected[24];
 for(unsigned test=0;test<4;test++){
  memset(bytes,0xa5,sizeof(bytes));memset(expected,0xa5,sizeof(expected));for(unsigned i=0;i<3;i++)memcpy(expected+offsets[test][i],ids+i,sizeof(unsigned));
  BYTE_CHECK(syscall(number,bytes+offsets[test][0],bytes+offsets[test][1],bytes+offsets[test][2])==0);BYTE_CHECK(!memcmp(bytes,expected,sizeof(bytes)));
 }
 void *cross=area+page-2;unsigned x=UINT_MAX,y=UINT_MAX,z=UINT_MAX;memset(cross,0xa5,2);errno=0;
 BYTE_CHECK(syscall(number,cross,&y,&z)==-1&&errno==EFAULT);BYTE_CHECK(y==UINT_MAX&&z==UINT_MAX);prefix[0]=0;memcpy(prefix,cross,2);
 memset(cross,0xa5,2);x=z=UINT_MAX;errno=0;BYTE_CHECK(syscall(number,&x,cross,&z)==-1&&errno==EFAULT);BYTE_CHECK(x==ids[0]&&z==UINT_MAX);prefix[1]=0;memcpy(prefix+1,cross,2);
 memset(cross,0xa5,2);x=y=UINT_MAX;errno=0;BYTE_CHECK(syscall(number,&x,&y,cross)==-1&&errno==EFAULT);BYTE_CHECK(x==ids[0]&&y==ids[1]);prefix[2]=0;memcpy(prefix+2,cross,2);
 unsigned char *fit=area+page-13,tail[13];memset(fit,0xa5,13);memset(tail,0xa5,sizeof(tail));for(unsigned i=0;i<3;i++)memcpy(tail+4*i,ids+i,sizeof(unsigned));BYTE_CHECK(syscall(number,fit,fit+4,fit+8)==0);BYTE_CHECK(!memcmp(fit,tail,sizeof(tail)));
#undef BYTE_CHECK
 return 0;
}
#endif
