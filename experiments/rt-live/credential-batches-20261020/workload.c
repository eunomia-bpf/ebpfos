// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdio.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
static int check(unsigned group)
{
 uid_t real=2001+group*100,effective=2002+group*100,saved=2003+group*100;
 gid_t rg=3001+group*100,eg=3002+group*100,sg=3003+group*100;
 if(setresgid(rg,eg,sg)||setresuid(real,effective,saved))return 1;
 uid_t a,b,c;gid_t x,y,z;
 if(getresuid(&a,&b,&c)||getresgid(&x,&y,&z))return 2;
 if(a!=real||b!=effective||c!=saved||x!=rg||y!=eg||z!=sg)return 3;
 for(unsigned i=0;i<128;++i){
  if(syscall(SYS_getuid)!=real||syscall(SYS_geteuid)!=effective||syscall(SYS_getgid)!=rg||syscall(SYS_getegid)!=eg)return 4;
 }
 return 0;
}
int main(void)
{
 pid_t children[2];
 for(unsigned group=0;group<2;++group){children[group]=fork();if(children[group]<0)return 5;if(!children[group])_exit(check(group));}
 for(unsigned group=0;group<2;++group){int status;if(waitpid(children[group],&status,0)!=children[group]||!WIFEXITED(status)||WEXITSTATUS(status))return 6;}
 if(syscall(SYS_getuid)||syscall(SYS_geteuid)||syscall(SYS_getgid)||syscall(SYS_getegid))return 7;
 puts("1024 distinct credential getter results pass; parent credentials unchanged");return 0;
}
