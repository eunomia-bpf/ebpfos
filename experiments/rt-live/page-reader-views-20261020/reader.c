// SPDX-License-Identifier: GPL-2.0-only
/* Credential drop and writable-alias checks precede ordinary mapped reads. */
#include "../shared-write-views-20261020/shared_test.c"
extern int __real_execv(const char *,char *const []);
static int read_pages(void)
{
 unsigned group,units;
 if(scanf("%u %u",&group,&units)!=2||group>1||!units)return 110;
 for(unsigned i=0;i<units;i++){
  int fd=open("/shared.db",O_RDONLY|O_CLOEXEC);struct stat st;
  if(fd<0||fstat(fd,&st)||st.st_size<=0||st.st_size%4096)return 111;
  size_t bytes=(size_t)st.st_size,pages=bytes/4096;
  const unsigned char *mapped=mmap(NULL,bytes,PROT_READ,MAP_SHARED,fd,0);
  close(fd);if(mapped==MAP_FAILED)return 112;
  uint64_t value=UINT64_C(14695981039346656037),word;
  if(group){memcpy(&value,mapped+((i*7919U+37U)%pages)*4096,sizeof(value));}
  else for(size_t page=0;page<pages;page++){
   memcpy(&word,mapped+page*4096,sizeof(word));value=(value^word)*UINT64_C(1099511628211);
  }
  if(munmap((void *)mapped,bytes))return 113;
  printf("%u,%llu\n",i,(unsigned long long)value);
 }
 return ferror(stdout)?114:0;
}
int __wrap_execv(const char *path,char *const argv[])
{
 if(!getenv("RT_PAGE_READER"))return __real_execv(path,argv);
 int result=read_pages();if(fflush(stdout))result=115;_exit(result);
}
