// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
static const char *names[]={"rt-head-1234567","1234567-rt-tail","rt-wrong-123456"};
static int put(const char *name,const char *value)
{
 char path[256];snprintf(path,sizeof(path),"/trace/%s",name);
 int fd=open(path,O_WRONLY|O_TRUNC|O_CLOEXEC);if(fd<0){perror(path);return 1;}
 size_t n=strlen(value);int bad=write(fd,value,n)!=(ssize_t)n;close(fd);return bad;
}
static int exercise(void)
{
 pid_t children[3];
 for(unsigned i=0;i<3;i++){
  children[i]=fork();if(children[i]<0)return 1;
  if(!children[i]){
   if(prctl(PR_SET_NAME,names[i]))_exit(1);
   for(unsigned n=0;n<3;n++){struct timespec t={.tv_nsec=1000000};if(nanosleep(&t,NULL))_exit(2);}
   _exit(0);
  }
 }
 for(unsigned i=0;i<3;i++){int status=-1;if(waitpid(children[i],&status,0)!=children[i]||status)return 2;}
 return 0;
}
int main(void)
{
 if(mkdir("/trace",0700)&&errno!=EEXIST)return 10;
 if(mount("tracefs","/trace","tracefs",0,NULL)){perror("tracefs");return 11;}
 const char *prefix="events/sched/sched_switch/";
 char enable[128],filter[128];snprintf(enable,sizeof(enable),"%senable",prefix);snprintf(filter,sizeof(filter),"%sfilter",prefix);
 const char *patterns[]={"rt-head*","*rt-tail","rt-absent*","*absent","rt-head-123456789*","*01234567890123456789"};
 const unsigned expected[]={1,2,0,0,0,0};
 puts("index,expected,observed,errors");
 for(unsigned repeat=0;repeat<4;repeat++)for(unsigned i=0;i<6;i++){
  char condition[160];snprintf(condition,sizeof(condition),"prev_comm ~ \"%s\"\n",patterns[i]);
  if(put("tracing_on","0\n")||put(enable,"0\n")||put("trace","\n")||put(filter,condition)||put(enable,"1\n")||put("tracing_on","1\n"))return 12;
  if(exercise()||put("tracing_on","0\n")||put(enable,"0\n"))return 13;
  FILE *stream=fopen("/trace/trace","r");if(!stream)return 14;
  char *line=NULL;size_t capacity=0;unsigned seen=0,errors=0;
  while(getline(&line,&capacity,stream)>=0){
   char *comm=strstr(line,"prev_comm=");if(!comm)continue;comm+=10;
   unsigned found=0;
   for(unsigned j=0;j<3;j++)if(!strncmp(comm,names[j],15)&&comm[15]==' '){seen|=1U<<j;found=1;}
   errors+=!found;
  }
  errors+=ferror(stream);free(line);errors+=fclose(stream)!=0;errors+=seen!=expected[i];
  printf("%u,%u,%u,%u\n",repeat*6+i,expected[i],seen,errors);
  if(errors)return 15;
 }
 if(put(filter,"0\n")||umount("/trace"))return 16;
 return 0;
}
