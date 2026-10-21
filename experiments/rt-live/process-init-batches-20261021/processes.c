// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <fenv.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>
#define CHILDREN 128
#define TERMINALS 64
static volatile sig_atomic_t delivered;
static void receive(int signal){delivered=signal;}
static int transfer(int fd,void*buffer,size_t length,int output)
{
 unsigned char*p=buffer;while(length){ssize_t n=output?write(fd,p,length):read(fd,p,length);if(n<0&&errno==EINTR)continue;if(n<=0)return 1;p+=n;length-=n;}return 0;
}
struct result {unsigned id,signal,rounding;uint64_t bits;};
static int child(char**argv)
{
 unsigned id=strtoul(argv[2],0,10);int ready=atoi(argv[3]),release=atoi(argv[4]),response=atoi(argv[5]);
 sigset_t blocked,prior;sigemptyset(&blocked);sigaddset(&blocked,SIGUSR1);if(sigprocmask(SIG_BLOCK,&blocked,&prior))return 1;
 struct sigaction action={.sa_handler=receive};sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,0))return 1;
 unsigned char token=id;if(transfer(ready,&token,1,1)||transfer(release,&token,1,0))return 1;
 while(!delivered)sigsuspend(&prior);
 volatile double input=id+1.0,scale=0.5,offset=0.25;double answer=input*scale+offset;
 struct result result={.id=id,.signal=delivered,.rounding=fegetround()};memcpy(&result.bits,&answer,8);
 if(result.signal!=SIGUSR1||result.rounding!=FE_TONEAREST||transfer(response,&result,sizeof(result),1))return 1;
 return close(ready)||close(release)||close(response)?1:0;
}
int main(int argc,char**argv)
{
 if(argc==6&&!strcmp(argv[1],"--child"))return child(argv);
 int ready[2],release[2],response[2];if(pipe(ready)||pipe(release)||pipe(response)||fesetround(FE_DOWNWARD))return 1;
 pid_t children[CHILDREN];
 for(unsigned i=0;i<CHILDREN;i++){
  children[i]=fork();if(children[i]<0)return 1;if(!children[i]){
   if(close(ready[0])||close(release[1])||close(response[0]))_exit(1);
   char id[16],a[16],b[16],c[16];snprintf(id,sizeof(id),"%u",i);snprintf(a,sizeof(a),"%d",ready[1]);snprintf(b,sizeof(b),"%d",release[0]);snprintf(c,sizeof(c),"%d",response[1]);
   execl("/map-workload","/map-workload","--child",id,a,b,c,(char*)0);_exit(127);
  }
 }
 if(close(ready[1])||close(release[0])||close(response[1]))return 1;
 unsigned seen[CHILDREN]={0};for(unsigned i=0;i<CHILDREN;i++){unsigned char id;if(transfer(ready[0],&id,1,0)||id>=CHILDREN||seen[id]++)return 1;}
 for(unsigned i=0;i<CHILDREN;i++)if(kill(children[i],SIGUSR1))return 1;
 unsigned char tokens[CHILDREN]={0};if(transfer(release[1],tokens,sizeof(tokens),1))return 1;
 struct result results[CHILDREN];memset(seen,0,sizeof(seen));
 for(unsigned i=0;i<CHILDREN;i++){struct result result;if(transfer(response[0],&result,sizeof(result),0)||result.id>=CHILDREN||seen[result.id]++)return 1;results[result.id]=result;}
 puts("kind,case,signal,rounding,value");
 for(unsigned i=0;i<CHILDREN;i++){
  int status;if(waitpid(children[i],&status,0)!=children[i]||!WIFEXITED(status)||WEXITSTATUS(status))return 1;
  double expected=(i+1)*0.5+0.25;uint64_t bits;memcpy(&bits,&expected,8);
  if(results[i].bits!=bits||results[i].signal!=SIGUSR1||results[i].rounding!=FE_TONEAREST)return 1;
  printf("process,%u,%u,%u,%llu\n",i,results[i].signal,results[i].rounding,(unsigned long long)bits);
 }
 if(fegetround()!=FE_DOWNWARD||close(ready[0])||close(release[1])||close(response[0]))return 1;
 if(mkdir("/dev/pts",0755)&&errno!=EEXIST)return 1;
 if(mount("devpts","/dev/pts","devpts",0,0)&&errno!=EBUSY)return 1;
 if(symlink("/dev/pts/ptmx","/dev/ptmx")&&errno!=EEXIST)return 1;
 int masters[TERMINALS],slaves[TERMINALS];
 for(unsigned i=0;i<TERMINALS;i++){
  masters[i]=open("/dev/ptmx",O_RDWR|O_NOCTTY);if(masters[i]<0){perror("ptmx");return 1;}
  unsigned number;int unlock=0;if(ioctl(masters[i],TIOCGPTN,&number)||ioctl(masters[i],TIOCSPTLCK,&unlock))return 1;
  char name[64];snprintf(name,sizeof(name),"/dev/pts/%u",number);slaves[i]=open(name,O_RDWR|O_NOCTTY);if(slaves[i]<0)return 1;
  struct termios settings;if(tcgetattr(slaves[i],&settings))return 1;cfmakeraw(&settings);if(tcsetattr(slaves[i],TCSANOW,&settings))return 1;
 }
 for(unsigned i=0;i<TERMINALS;i++){
  uint64_t sent=0x1234567800000000ULL+i,received=0;if(transfer(masters[i],&sent,8,1)||transfer(slaves[i],&received,8,0)||received!=sent)return 1;
  printf("terminal,%u,0,0,%llu\n",i,(unsigned long long)received);
  if(close(slaves[i])||close(masters[i]))return 1;
 }
 return 0;
}
