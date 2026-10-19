#define _GNU_SOURCE
#include <grp.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 gid_t ids[4097] __attribute__((aligned(64)));unsigned errors=0;uint64_t begin=ns();
 for(unsigned i=0;i<512;++i)if(syscall(SYS_getgroups,4097,ids)!=4097)++errors;
 uint64_t end=ns();for(unsigned i=0;i<4097;++i)if(ids[i]!=i)++errors;
 if(errors||!begin||end<=begin)return 3;
 char path[512];if(snprintf(path,sizeof(path),"%s-calls.csv",argv[1])>=(int)sizeof(path))return 4;
 FILE *f=fopen(path,"w");if(!f)return 4;
 fputs("calls,groups,buffer_alignment,begin_ns,end_ns,elapsed_ns,errors,clock\n",f);
 fprintf(f,"512,4097,64,%llu,%llu,%llu,0,CLOCK_MONOTONIC\n",(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin));
 return fclose(f)?5:0;
}
