// SPDX-License-Identifier: GPL-2.0-only
#ifndef RT_CREDENTIAL_ALIAS_OUTPUTS_H
#define RT_CREDENTIAL_ALIAS_OUTPUTS_H
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
static int credential_alias(long number,const unsigned ids[3],unsigned *checks){
 static unsigned char *area;static long page;
 if(!area){page=sysconf(_SC_PAGESIZE);if(page<4096)return -1;area=mmap(NULL,3*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED){area=NULL;return -1;}memset(area,0xa5,3*page);if(mprotect(area+page,page,PROT_NONE)||mprotect(area+2*page,page,PROT_READ))return -1;}
#define CREDENTIAL_CHECK(x) do {(*checks)++;if(!(x)){fprintf(stderr,"credential alias check %u syscall %ld errno %d\n",*checks,number,errno);return -1;}}while(0)
 unsigned x=UINT_MAX,y=UINT_MAX,z=UINT_MAX;void *readonly=area+2*page,*guard=area+page;unsigned canary=0;memcpy(&canary,readonly,sizeof(canary));
 CREDENTIAL_CHECK(syscall(number,&x,&x,&x)==0);CREDENTIAL_CHECK(x==ids[2]);
 x=y=UINT_MAX;CREDENTIAL_CHECK(syscall(number,&x,&x,&y)==0);CREDENTIAL_CHECK(x==ids[1]&&y==ids[2]);
 x=y=UINT_MAX;CREDENTIAL_CHECK(syscall(number,&x,&y,&x)==0);CREDENTIAL_CHECK(x==ids[2]&&y==ids[1]);
 x=y=UINT_MAX;CREDENTIAL_CHECK(syscall(number,&x,&y,&y)==0);CREDENTIAL_CHECK(x==ids[0]&&y==ids[2]);
 x=y=UINT_MAX;errno=0;CREDENTIAL_CHECK(syscall(number,&x,&y,NULL)==-1&&errno==EFAULT);CREDENTIAL_CHECK(x==ids[0]&&y==ids[1]);
 x=z=UINT_MAX;errno=0;CREDENTIAL_CHECK(syscall(number,&x,NULL,&z)==-1&&errno==EFAULT);CREDENTIAL_CHECK(x==ids[0]&&z==UINT_MAX);
 y=z=UINT_MAX;errno=0;CREDENTIAL_CHECK(syscall(number,NULL,&y,&z)==-1&&errno==EFAULT);CREDENTIAL_CHECK(y==UINT_MAX&&z==UINT_MAX);
 y=z=UINT_MAX;errno=0;CREDENTIAL_CHECK(syscall(number,readonly,&y,&z)==-1&&errno==EFAULT);CREDENTIAL_CHECK(y==UINT_MAX&&z==UINT_MAX&&!memcmp(readonly,&canary,sizeof(canary)));
 x=z=UINT_MAX;errno=0;CREDENTIAL_CHECK(syscall(number,&x,readonly,&z)==-1&&errno==EFAULT);CREDENTIAL_CHECK(x==ids[0]&&z==UINT_MAX&&!memcmp(readonly,&canary,sizeof(canary)));
 x=y=UINT_MAX;errno=0;CREDENTIAL_CHECK(syscall(number,&x,&y,readonly)==-1&&errno==EFAULT);CREDENTIAL_CHECK(x==ids[0]&&y==ids[1]&&!memcmp(readonly,&canary,sizeof(canary)));
 unsigned *tail=(void*)(area+page-sizeof(unsigned));*tail=UINT_MAX;z=UINT_MAX;errno=0;CREDENTIAL_CHECK(syscall(number,tail,guard,&z)==-1&&errno==EFAULT);CREDENTIAL_CHECK(*tail==ids[0]&&z==UINT_MAX);
 unsigned *fit=(void*)(area+page-3*sizeof(unsigned));for(unsigned i=0;i<3;i++)fit[i]=UINT_MAX;CREDENTIAL_CHECK(syscall(number,fit,fit+1,fit+2)==0);CREDENTIAL_CHECK(!memcmp(fit,ids,3*sizeof(unsigned)));
#undef CREDENTIAL_CHECK
 return 0;
}
#endif
