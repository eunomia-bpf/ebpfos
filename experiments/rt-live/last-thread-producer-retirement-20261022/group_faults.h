// SPDX-License-Identifier: GPL-2.0-only
#ifndef RT_GROUP_COPY_FAULTS_H
#define RT_GROUP_COPY_FAULTS_H
#define GROUP_CAPACITY 66
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <unistd.h>
static int group_faults(unsigned count,const gid_t *expected,unsigned *checks){
 static unsigned char *area;static long page;
 if(!area){page=sysconf(_SC_PAGESIZE);if(page<4096)return -1;area=mmap(NULL,3*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED){area=NULL;return -1;}memset(area,0xa5,3*page);if(mprotect(area+page,page,PROT_NONE)||mprotect(area+2*page,page,PROT_READ))return -1;}
#define GROUP_CHECK(x) do {(*checks)++;if(!(x)){fprintf(stderr,"group copy check %u count %u errno %d\n",*checks,count,errno);return -1;}}while(0)
 void *bad=area+page,*readonly=area+2*page;long fault_result=count?-1:0;
 errno=0;GROUP_CHECK(syscall(SYS_getgroups,GROUP_CAPACITY,NULL)==fault_result&&(!count||errno==EFAULT));
 errno=0;GROUP_CHECK(syscall(SYS_getgroups,GROUP_CAPACITY,bad)==fault_result&&(!count||errno==EFAULT));
 errno=0;GROUP_CHECK(syscall(SYS_getgroups,GROUP_CAPACITY,readonly)==fault_result&&(!count||errno==EFAULT));
 errno=0;GROUP_CHECK(syscall(SYS_getgroups,GROUP_CAPACITY,(void*)UINTPTR_MAX)==fault_result&&(!count||errno==EFAULT));
 unsigned char canary[GROUP_CAPACITY*sizeof(gid_t)];memset(canary,0xa5,sizeof(canary));GROUP_CHECK(!memcmp(readonly,canary,sizeof(canary)));
 gid_t *tail=(void*)(area+page-sizeof(gid_t));*tail=UINT_MAX;errno=0;GROUP_CHECK(syscall(SYS_getgroups,GROUP_CAPACITY,tail)==(count>1?-1:(long)count)&&(count<=1||errno==EFAULT));GROUP_CHECK(*tail==(count?expected[0]:UINT_MAX));
 gid_t *fit=(void*)(area+page-GROUP_CAPACITY*sizeof(gid_t)),full[GROUP_CAPACITY];for(unsigned i=0;i<GROUP_CAPACITY;i++){fit[i]=UINT_MAX;full[i]=i<count?expected[i]:UINT_MAX;}GROUP_CHECK(syscall(SYS_getgroups,GROUP_CAPACITY,fit)==count);GROUP_CHECK(!memcmp(fit,full,sizeof(full)));
 errno=0;GROUP_CHECK(syscall(SYS_getgroups,(int)count-1,bad)==-1&&errno==EINVAL);
 errno=0;GROUP_CHECK(syscall(SYS_getgroups,-1,bad)==-1&&errno==EINVAL);
#undef GROUP_CHECK
 return 0;
}
#endif
