// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/times.h>
#include <time.h>
#include <unistd.h>
static volatile unsigned long long work;
static int process_ticks(unsigned long long *user,unsigned long long *system)
{
 FILE *stream=fopen("/proc/self/stat","r");if(!stream)return 1;
 char line[4096];int error=!fgets(line,sizeof(line),stream);error|=fclose(stream)!=0;if(error)return 1;
 char *cursor=strrchr(line,')');if(!cursor||cursor[1]!=' ')return 1;cursor+=2;
 for(unsigned field=3;field<=15;++field){
  char *end=strchr(cursor,' ');if(!end)return 1;
  if(field==14)*user=strtoull(cursor,NULL,10);
  if(field==15)*system=strtoull(cursor,NULL,10);
  cursor=end+1;
 }
 return 0;
}
int main(void)
{
 long hz=sysconf(_SC_CLK_TCK);if(hz<=0)return 1;
 clock_t elapsed_before=0;struct tms previous={0};
 for(unsigned trial=0;trial<24;++trial){
  for(unsigned i=0;i<1000000;++i)work=work*6364136223846793005ULL+i+trial;
  struct tms before,after;clock_t first=times(&before);unsigned long long user=0,system=0;
  if(first==(clock_t)-1||process_ticks(&user,&system))return 2;
  clock_t last=times(&after);if(last==(clock_t)-1)return 3;
  if(first<elapsed_before||last<first||before.tms_utime<previous.tms_utime||before.tms_stime<previous.tms_stime)return 4;
  if(user<(unsigned long long)before.tms_utime||user>(unsigned long long)after.tms_utime||system<(unsigned long long)before.tms_stime||system>(unsigned long long)after.tms_stime)return 5;
  elapsed_before=last;previous=after;
 }
 if(previous.tms_utime+previous.tms_stime<=0)return 6;
 puts("24 process-clock comparisons pass");return 0;
}
