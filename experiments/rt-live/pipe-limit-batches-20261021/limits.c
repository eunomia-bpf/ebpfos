// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
static const char*paths[]={"/proc/sys/fs/pipe-user-pages-soft","/proc/sys/fs/pipe-user-pages-hard"};
static unsigned long original[2];static int restore_needed;
static int setting(unsigned which,unsigned long value)
{int fd=open(paths[which],O_WRONLY);if(fd<0)return 1;char text[32];int n=snprintf(text,sizeof(text),"%lu\n",value);int bad=write(fd,text,n)!=n;return close(fd)||bad;}
static void restore(void)
{if(restore_needed&&(setting(1,original[1])||setting(0,original[0])))_exit(125);}
#define LIMIT_CHECK(label,expression) do{checks++;if(!(expression)){errors++;dprintf(STDERR_FILENO,"pipe limits case %u %s errno %d\n",test,label,errno);}}while(0)
static int child(unsigned test)
{
 unsigned checks=0,errors=0;LIMIT_CHECK("drop supplementary groups and credentials",setgroups(0,0)==0&&setresgid(802,802,802)==0&&setresuid(802,802,802)==0);uid_t real=0,effective=0,saved=0;LIMIT_CHECK("check unprivileged credentials",getresuid(&real,&effective,&saved)==0&&real==802&&effective==802&&saved==802);
 for(unsigned cycle=0;cycle<2;cycle++){
  int pipes[12][2],accepted=0,denied=0;
  for(unsigned i=0;i<12;i++){errno=0;if(pipe2(pipes[i],O_CLOEXEC)){denied=errno;break;}accepted++;int size=fcntl(pipes[i][0],F_GETPIPE_SZ);LIMIT_CHECK("soft limit reduces subsequent pipe capacity",size==(i==0?65536:8192));}
  LIMIT_CHECK("hard limit stops the tenth pipe",accepted==9&&denied==ENFILE);if(accepted!=9)return 1;
  errno=0;int grow=fcntl(pipes[1][1],F_SETPIPE_SZ,65536),grow_error=errno;LIMIT_CHECK("growth beyond hard allowance is refused",grow==-1&&grow_error==EPERM&&fcntl(pipes[1][0],F_GETPIPE_SZ)==8192);
  LIMIT_CHECK("shrink releases charged pages",fcntl(pipes[0][0],F_SETPIPE_SZ,4096)==4096);
  errno=0;grow=fcntl(pipes[0][1],F_SETPIPE_SZ,8192);grow_error=errno;LIMIT_CHECK("growth above soft allowance is refused",grow==-1&&grow_error==EPERM&&fcntl(pipes[0][0],F_GETPIPE_SZ)==4096);
  for(unsigned i=1;i<9;i++)LIMIT_CHECK("close capped pipes",close(pipes[i][0])==0&&close(pipes[i][1])==0);
  LIMIT_CHECK("released allowance permits original capacity",fcntl(pipes[0][0],F_SETPIPE_SZ,65536)==65536&&fcntl(pipes[0][1],F_GETPIPE_SZ)==65536);
  LIMIT_CHECK("close final pipe",close(pipes[0][0])==0&&close(pipes[0][1])==0);
  int fresh[2]={-1,-1};LIMIT_CHECK("create pipe after complete release",pipe2(fresh,O_CLOEXEC)==0);if(fresh[0]<0)return 1;LIMIT_CHECK("complete release restores initial allowance",fcntl(fresh[0],F_GETPIPE_SZ)==65536);LIMIT_CHECK("close fresh pipe",close(fresh[0])==0&&close(fresh[1])==0);
 }
 dprintf(STDOUT_FILENO,"%u,2,65536,8192,9,%d,%u,%u\n",test,ENFILE,checks,errors);return errors?1:0;
}
int main(void)
{
 for(unsigned i=0;i<2;i++){FILE*f=fopen(paths[i],"r");if(!f)return 2;int ok=fscanf(f,"%lu",&original[i])==1;fclose(f);if(!ok)return 3;}
 restore_needed=1;if(atexit(restore)||setting(1,32)||setting(0,16))return 4;
 puts("case,cycles,initial_capacity,capped_capacity,accepted,denied_errno,checks,errors");fflush(stdout);
 for(unsigned test=0;test<64;test++){pid_t pid=fork();if(pid<0)return 5;if(!pid)_exit(child(test));int status=0;if(waitpid(pid,&status,0)!=pid||!WIFEXITED(status)||WEXITSTATUS(status))return 6;}
 return 0;
}
