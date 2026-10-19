/* Matched ordinary syscall inputs; complete BusyBox jobs are timed separately. */
#define _GNU_SOURCE
#include <grp.h>
#include <stdio.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>

static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;
 return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 gid_t gids[257] __attribute__((aligned(64)));
 const unsigned calls=8192;unsigned errors=0;uint64_t begin=now();
 for(unsigned i=0;i<calls;i++)if(syscall(SYS_getgroups,257,gids)!=257)errors++;
 uint64_t end=now();
 for(unsigned i=0;i<257;i++)if(gids[i]!=i)errors++;
 if(errors||!begin||end<=begin)return 3;
 char path[4096];snprintf(path,sizeof(path),"%s-getgroups-calls.csv",argv[1]);FILE *out=fopen(path,"w");if(!out)return 4;
 fprintf(out,"calls,begin_ns,end_ns,elapsed_ns,groups,buffer_alignment,errors,clock\n%u,%llu,%llu,%llu,257,64,%u,CLOCK_MONOTONIC\n",
 calls,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),errors);fclose(out);return 0;
}
