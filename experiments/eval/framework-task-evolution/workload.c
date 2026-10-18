// SPDX-License-Identifier: GPL-2.0-only
#define main retained_application_main
#include "../mmap-offset-specialization/applications.c"
#undef main
#include <errno.h>
static uint64_t raw_ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))exit(80);return(uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(int argc,char **argv){
 if(argc!=3)return 1;char path[512];if(snprintf(path,sizeof(path),"%s-checks.csv",argv[2])>=(int)sizeof(path))return 2;
 FILE *checks=fopen(path,"w");if(!checks)return 3;fprintf(checks,"input,passed\n");
 const unsigned offsets[]={0,4096,8192,1,4095,4097};unsigned bad=0;
 for(unsigned i=0;i<6;++i){errno=0;void *p=mmap(0,4096,3,MAP_PRIVATE|MAP_ANONYMOUS,-1,offsets[i]);int pass;
  if(i<3){pass=p!=MAP_FAILED&&*(volatile unsigned char*)p==0;if(p!=MAP_FAILED){*(volatile unsigned char*)p=37;pass&=*(volatile unsigned char*)p==37;pass&=munmap(p,4096)==0;}}
  else pass=p==MAP_FAILED&&errno==EINVAL;
  fprintf(checks,"%u,%d\n",offsets[i],pass);bad+=!pass;
 }if(fclose(checks)||bad)return 4;
 unsigned units=!strcmp(argv[1],"pairs")?10000:1;uint64_t begin=raw_ns();int result=0;
 if(!strcmp(argv[1],"sqlite")){if(snprintf(path,sizeof(path),"%s.db",argv[2])>=(int)sizeof(path))return 5;result=database(path);if(unlink(path))return 6;}
 else if(!strcmp(argv[1],"pairs"))for(unsigned i=0;i<units;++i){void *p=mmap(0,4096,3,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(p==MAP_FAILED||munmap(p,4096))return 7;}
 else return 8;
 uint64_t end=raw_ns();if(result)return result;if(snprintf(path,sizeof(path),"%s-workload.csv",argv[2])>=(int)sizeof(path))return 9;
 FILE *out=fopen(path,"w");if(!out)return 10;
 fprintf(out,"workload,pid,units,begin_ns,end_ns,elapsed_ns,errors,clock\n%s,%ld,%u,%llu,%llu,%llu,0,CLOCK_MONOTONIC_RAW\n",argv[1],(long)getpid(),units,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin));return fclose(out)?11:0;
}
