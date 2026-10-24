// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#define CHECK(expression) do{checks++;if(!(expression)){fprintf(stderr,"refused view probe check %u failed\n",checks);return 1;}}while(0)
int main(void)
{
 unsigned checks=0;unsigned char *bytes=mmap(NULL,8192,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(bytes!=MAP_FAILED);
 unsigned char dirty=0;for(unsigned i=0;i<8192;i++)dirty|=bytes[i];CHECK(dirty==0);
 uint64_t *words=(void*)bytes;words[0]=11;words[511]=22;words[512]=33;words[1023]=44;
 CHECK(words[0]==11&&words[511]==22&&words[512]==33&&words[1023]==44);
 CHECK(mprotect(bytes+4096,4096,PROT_READ)==0);words[0]++;
 uint64_t first=words[0],second=words[511],third=words[512],last=words[1023];CHECK(first==12&&second==22&&third==33&&last==44);
 CHECK(munmap(bytes,8192)==0);
 printf("checks,errors,mapped_bytes,zero_bytes,first,second,third,last\n%u,0,8192,8192,%llu,%llu,%llu,%llu\n",checks,(unsigned long long)first,(unsigned long long)second,(unsigned long long)third,(unsigned long long)last);
 return 0;
}
