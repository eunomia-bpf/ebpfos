// SPDX-License-Identifier: GPL-2.0-only
// Normal procfs mounts and credential-dropped readers of our own child tasks.
#define _GNU_SOURCE
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>
#include <grp.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

struct policy {const char *name;unsigned hidepid,uid,dumpable,override;int expected;};
static const struct policy policies[]={
 {"default-cross",0,5001,1,0,0},
 {"access-cross",1,5001,1,0,EPERM},
 {"invisible-cross",2,5001,1,0,ENOENT},
 {"ptrace-cross",4,5001,1,0,ENOENT},
 {"access-owner",1,5000,1,0,0},
 {"invisible-owner",2,5000,1,0,0},
 {"ptrace-owner",4,5000,1,0,0},
 {"access-owner-nondumpable",1,5000,0,0,EPERM},
 {"invisible-owner-nondumpable",2,5000,0,0,ENOENT},
 {"ptrace-owner-nondumpable",4,5000,0,0,ENOENT},
 {"access-group-override",1,5001,0,1,0},
 {"invisible-group-override",2,5001,0,1,0},
 {"ptrace-ignores-group",4,5001,0,1,ENOENT},
 {"invisible-admin",2,0,0,0,0},
 {"ptrace-admin",4,0,0,0,0},
 {"default-cross-nondumpable",0,5001,0,0,0},
};
struct answer {uint64_t begin,end;unsigned attempts,successes,data_checks;int observed,error;};
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(90);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static int credentials(unsigned uid,unsigned override){gid_t group=4242;return setgroups(override?1:0,&group)||setresgid(uid,uid,uid)||setresuid(uid,uid,uid);}
static int target(int *release,unsigned dumpable){
 int commands[2],ready[2];if(pipe(commands)||pipe(ready))return -1;
 pid_t pid=fork();if(pid<0)return -1;
 if(!pid){close(commands[1]);close(ready[0]);
  char ok='R';if(prctl(PR_SET_PDEATHSIG,SIGKILL)||credentials(5000,0)||prctl(PR_SET_DUMPABLE,dumpable)||prctl(PR_SET_NAME,"ev-proc-target",0,0,0))_exit(91);
  if(write(ready[1],&ok,1)!=1)_exit(92);close(ready[1]);
  if(read(commands[0],&ok,1)!=1)_exit(93);_exit(0);
 }
 close(commands[0]);close(ready[1]);char ok=0;if(read(ready[0],&ok,1)!=1||ok!='R')return -1;close(ready[0]);*release=commands[1];return pid;
}
static struct answer probe(unsigned which,const char *path,pid_t target_pid){
 struct answer out={};const struct policy *p=&policies[which];char name[16],data[8192];
 snprintf(name,sizeof(name),"ev-proc-%02u",which);
 if(prctl(PR_SET_PDEATHSIG,SIGKILL)||credentials(p->uid,p->override)||prctl(PR_SET_NAME,name,0,0,0)||getuid()!=p->uid||getgid()!=p->uid){out.error=1;return out;}
 out.begin=ns();
 for(unsigned i=0;i<8192;++i){
  errno=0;int fd=open(path,O_RDONLY|O_CLOEXEC);out.observed=fd<0?errno:0;++out.attempts;
  if(out.observed!=p->expected){out.error=2;if(fd>=0)close(fd);break;}
  if(fd<0)continue;++out.successes;
  ssize_t total=0,n=0;
  while(total<(ssize_t)sizeof(data)-1&&(n=read(fd,data+total,sizeof(data)-1-total))>0)total+=n;
  if(n<0||close(fd)||total<=0||total==(ssize_t)sizeof(data)-1){out.error=3;break;}data[total]=0;
  unsigned uid[4]={};long pid=-1;char *u=strstr(data,"\nUid:\t"),*t=strstr(data,"\nPid:\t");
  if(!u||!t||sscanf(u,"\nUid:\t%u%u%u%u",&uid[0],&uid[1],&uid[2],&uid[3])!=4||sscanf(t,"\nPid:\t%ld",&pid)!=1||pid!=target_pid||uid[0]!=5000||uid[1]!=5000||uid[2]!=5000||uid[3]!=5000||strncmp(data,"Name:\tev-proc-target\n",20)){out.error=4;break;}
  ++out.data_checks;
 }
 out.end=ns();return out;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 char mountpoint[256],file[512],csv[512],options[96];
 snprintf(mountpoint,sizeof(mountpoint),"/tmp/ev-proc-%ld",(long)getpid());
 if(snprintf(csv,sizeof(csv),"%s-proc.csv",argv[1])>=(int)sizeof(csv)||mkdir(mountpoint,0755))return 3;
 int release[2];pid_t tasks[2];for(unsigned d=0;d<2;++d){tasks[d]=target(&release[d],d);if(tasks[d]<0)return 4;}
 FILE *out=fopen(csv,"w");if(!out)return 5;
 fputs("case,name,hidepid,caller_uid,target_uid,target_dumpable,group_override,target_pid,expected_errno,observed_errno,attempts,successes,data_checks,begin_ns,end_ns,duration_ns,ns_per_attempt,error\n",out);
 for(unsigned c=0;c<sizeof(policies)/sizeof(policies[0]);++c){
  const struct policy *p=&policies[c];snprintf(options,sizeof(options),"hidepid=%u,gid=4242",p->hidepid);
  if(mount("proc",mountpoint,"proc",0,options)){perror("mount proc");return 6;}
  snprintf(file,sizeof(file),"%s/%ld/status",mountpoint,(long)tasks[p->dumpable]);
  int channel[2];if(pipe(channel))return 7;pid_t child=fork();if(child<0)return 8;
  if(!child){close(channel[0]);struct answer a=probe(c,file,tasks[p->dumpable]);if(write(channel[1],&a,sizeof(a))!=sizeof(a))_exit(94);_exit(a.error?95:0);}
  close(channel[1]);struct answer a={};ssize_t got=read(channel[0],&a,sizeof(a));close(channel[0]);int status=0;if(waitpid(child,&status,0)!=child)return 9;
  fprintf(out,"%u,%s,%u,%u,5000,%u,%u,%ld,%d,%d,%u,%u,%u,%llu,%llu,%llu,%.3f,%d\n",c,p->name,p->hidepid,p->uid,p->dumpable,p->override,(long)tasks[p->dumpable],p->expected,a.observed,a.attempts,a.successes,a.data_checks,(unsigned long long)a.begin,(unsigned long long)a.end,(unsigned long long)(a.end-a.begin),a.attempts?(double)(a.end-a.begin)/a.attempts:0,a.error);fflush(out);
  if(umount(mountpoint)||got!=sizeof(a)||status||a.error){fprintf(stderr,"proc case failed case=%u status=%d error=%d errno=%d attempts=%u\n",c,status,a.error,a.observed,a.attempts);return 10;}
 }
 for(unsigned d=0;d<2;++d){char done='Q';if(write(release[d],&done,1)!=1||close(release[d]))return 11;int status=0;if(waitpid(tasks[d],&status,0)!=tasks[d]||status)return 12;}
 if(rmdir(mountpoint)||fclose(out))return 13;
 puts("EV_PROC_OK cases=16 attempts=131072 credentials=owner,cross,admin group_override=checked targets_reaped=2");return 0;
}
