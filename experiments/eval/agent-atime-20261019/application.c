// SPDX-License-Identifier: GPL-2.0-only
// Real GNU applications. Setup/validation are outside the inner app timer;
// the common measurement client additionally charges this complete workflow.
#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <errno.h>
#define FILES 1000
#define BYTES 4096
static void fail(const char *s){perror(s);exit(70);}
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))fail("clock");return(uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int run(char *const args[],const char *output){pid_t p=fork();if(p<0)fail("fork");if(!p){int fd=open(output,O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0||dup2(fd,2)<0)_exit(126);close(fd);execv(args[0],args);_exit(127);}int s;while(waitpid(p,&s,0)<0)if(errno!=EINTR)fail("wait");return WIFEXITED(s)?WEXITSTATUS(s):255;}
static void filename(char *p,int i){sprintf(p,"/data/tree/f%05d",i);}
static void init(void){if(mkdir("/data/tree",0700))fail("mkdir");char data[BYTES],p[128];for(int i=0;i<FILES;i++){memset(data,'a'+i%26,sizeof(data));memcpy(data,i%10==0?"agent-needle\n":"plain-record\n",13);filename(p,i);int fd=open(p,O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||write(fd,data,sizeof(data))!=sizeof(data)||close(fd))fail("create");}}
int main(int argc,char **argv){if(argc==2&&!strcmp(argv[1],"init")){init();return 0;}if(argc!=3)return 2;
 char p[128],artifact[1024],log[1024],check[1024],csv[1024];struct timespec t[2]={{1,0},{2,0}};
 uint64_t begin=now();for(int i=0;i<FILES;i++){filename(p,i);if(utimensat(AT_FDCWD,p,t,0))fail("utimensat");}if(utimensat(AT_FDCWD,"/data/tree",t,0))fail("directory times");uint64_t setup=now()-begin;
 snprintf(artifact,sizeof(artifact),"%s.artifact",argv[1]);snprintf(log,sizeof(log),"%s.app-log",argv[1]);snprintf(check,sizeof(check),"%s.check-log",argv[1]);snprintf(csv,sizeof(csv),"%s.application.csv",argv[1]);
 int tar=!strcmp(argv[2],"tar");if(!tar&&strcmp(argv[2],"grep"))return 2;
 char *tar_args[]={"/ld-linux-x86-64.so.2","--library-path","/","/gnu-tar","--format=ustar","--sort=name","--numeric-owner","--owner=0","--group=0","--mtime=@2","-cf",artifact,"-C","/data/tree",".",NULL};
 char *grep_args[]={"/ld-linux-x86-64.so.2","--library-path","/","/gnu-grep","-r","-l","agent-needle","/data/tree",NULL};
 begin=now();int rc=run(tar?tar_args:grep_args,log);uint64_t elapsed=now()-begin;if(rc)return 71;
 unsigned updated=0;for(int i=0;i<FILES;i++){struct stat st;filename(p,i);if(stat(p,&st))fail("stat");if(st.st_atim.tv_sec!=1||st.st_atim.tv_nsec)updated++;if(st.st_size!=BYTES||st.st_mtim.tv_sec!=2||st.st_mtim.tv_nsec||(st.st_mode&0777)!=0600)return 72;}
 uint64_t valid_begin=now();
 if(tar){char *args[]={"/ld-linux-x86-64.so.2","--library-path","/","/gnu-tar","-df",artifact,"-C","/data/tree",NULL};if(run(args,check))return 73;}
 else{FILE *f=fopen(log,"r");if(!f)fail("grep log");char line[128];unsigned seen=0;while(fgets(line,sizeof(line),f)){unsigned i;if(sscanf(line,"/data/tree/f%u",&i)!=1||i>=FILES||i%10)return 74;seen++;}fclose(f);if(seen!=FILES/10)return 75;}
 uint64_t validation=now()-valid_begin;FILE *f=fopen(csv,"w");if(!f)fail("csv");fprintf(f,"application,files,input_bytes,app_elapsed_ns,setup_ns,validation_ns,atimes_updated,content_and_mtime_pass,clock\n%s,%d,%d,%llu,%llu,%llu,%u,1,CLOCK_MONOTONIC\n",argv[2],FILES,FILES*BYTES,(unsigned long long)elapsed,(unsigned long long)setup,(unsigned long long)validation,updated);fclose(f);
 unlink(artifact);unlink(log);unlink(check);printf("%s: %d files checked\n",argv[2],FILES);return 0;
}
