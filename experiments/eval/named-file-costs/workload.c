// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static uint64_t now(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))exit(2);
 return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 const char *names[]={"/dev/null","/dev/full","/dev/zero"};
 const int minors[]={3,7,5};
 for(int i=0;i<3;i++)if(mknod(names[i],S_IFCHR|0600,makedev(1,minors[i]))&&errno!=EEXIST)return 3;
 int n=open(names[0],O_RDWR),f=open(names[1],O_WRONLY);char byte=0x5a;
 if(n<0||f<0)return 3;
 // Untimed controls still belong to the complete counted workload job.
 if(read(n,&byte,1)!=0||byte!=0x5a||write(n,&byte,1)!=1)return 4;
 errno=0;if(write(f,&byte,1)!=-1||errno!=ENOSPC)return 4;
 uint64_t begin=now(),calls=8192,bytes=0;
 if(!strcmp(argv[1],"dd")){
  calls=2048;bytes=8388608;pid_t child=fork();if(child<0)return 5;
  if(!child){execl("/bin/busybox","busybox","dd","if=/dev/zero","of=/dev/null","bs=4096","count=2048",NULL);_exit(127);}
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 5;
 }else for(unsigned i=0;i<calls;i++){
  if(!strcmp(argv[1],"read_null")){if(read(n,&byte,1)!=0||byte!=0x5a)return 6;}
  else if(!strcmp(argv[1],"write_null")){if(write(n,&byte,1)!=1)return 6;}
  else if(!strcmp(argv[1],"write_full")){errno=0;if(write(f,&byte,1)!=-1||errno!=ENOSPC)return 6;}
  else return 2;
 }
 uint64_t end=now();close(n);close(f);
 char path[4096];snprintf(path,sizeof(path),"%s-fileops.csv",argv[2]);FILE *out=fopen(path,"w");if(!out)return 7;
 fprintf(out,"workload,calls,bytes,begin_ns,end_ns,elapsed_ns,controls,clock\n%s,%llu,%llu,%llu,%llu,%llu,3,CLOCK_MONOTONIC_RAW\n",argv[1],(unsigned long long)calls,(unsigned long long)bytes,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin));
 return fclose(out)?7:0;
}
