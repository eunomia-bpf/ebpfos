// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/fsuid.h>
#include <sys/stat.h>
#include <unistd.h>
int main(int argc,char **argv)
{
 pid_t group=getpgrp();uid_t uid=2000+(unsigned)group;gid_t allowed=603;
 if(group<=0||uid<2001||setgroups(1,&allowed)||setresgid(501,502,503)||setresuid(uid,uid,uid))return 81;
 uid_t a,b,c;gid_t x,y,z,list[1];
 if(getresuid(&a,&b,&c)||getresgid(&x,&y,&z)||a!=uid||b!=uid||c!=uid||x!=501||y!=502||z!=503||getgroups(1,list)!=1||list[0]!=603)return 82;
 if((gid_t)setfsgid((gid_t)-1)!=502)return 83;
 if(access("/shared.db",R_OK))return 84;
 errno=0;if(access("/shared.db",W_OK)!=-1||errno!=EACCES)return 85;
 errno=0;int fd=open("/shared.db",O_WRONLY|O_CLOEXEC);if(fd>=0){close(fd);return 86;}if(errno!=EACCES)return 87;
 fd=open("/shared.db",O_RDONLY|O_CLOEXEC);if(fd<0)return 88;struct stat st;if(fstat(fd,&st)){close(fd);return 89;}close(fd);
 if((st.st_mode&0777)!=0440||st.st_gid!=603||st.st_uid)return 90;
 fd=open("/output/cli-credentials.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(fd<0)return 91;
 char row[256];int n=snprintf(row,sizeof(row),"%d,%d,%d,%u,%u,%lu,%lu,0\n",getpid(),getppid(),group,(unsigned)uid,502,(unsigned long)st.st_dev,(unsigned long)st.st_ino);
 int okay=n>0&&(size_t)n<sizeof(row)&&write(fd,row,n)==n;close(fd);if(!okay)return 92;
 char **command=calloc((size_t)argc+4,sizeof(*command));if(!command)return 93;
 command[0]="/ld.so";command[1]="--library-path";command[2]="/";command[3]="/sqlite3-real";
 for(int i=1;i<argc;i++)command[i+3]=argv[i];
 execv(command[0],command);perror("sqlite loader");return 93;
}
