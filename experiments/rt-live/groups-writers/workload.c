// SPDX-License-Identifier: GPL-2.0-only
/* Use real credential publication and BusyBox callers; never call a comparator test entry. */
#define _GNU_SOURCE
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#include <grp.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
int main(void){
 gid_t initial[]={10,20,30},ids[257],actual[257];
 if(setgroups(3,initial))return 2;
 int start[2],reply[2];if(pipe(start)||pipe(reply))return 2;
 pid_t child=fork();if(child<0)return 2;
 if(!child){close(start[1]);close(reply[0]);char token;
  for(unsigned i=0;i<32;++i){if(read(start[0],&token,1)!=1)_exit(3);gid_t kept[3];if(getgroups(3,kept)!=3||kept[0]!=10||kept[1]!=20||kept[2]!=30)_exit(4);if(write(reply[1],"K",1)!=1)_exit(3);}
  _exit(0);
 }
 close(start[0]);close(reply[1]);uint64_t checksum=0;
 for(unsigned iteration=0;iteration<32;++iteration){
  for(unsigned i=0;i<257;++i)ids[i]=2*((i*79+iteration)%257)+1;
  if(setgroups(257,ids)||getgroups(257,actual)!=257)return 5;
  for(unsigned i=0;i<257;++i){if(actual[i]!=2*i+1)return 6;checksum+=actual[i];}
  char token;if(write(start[1],"G",1)!=1||read(reply[0],&token,1)!=1||token!='K')return 7;
 }
 int status=0;if(waitpid(child,&status,0)!=child||status)return 8;
 close(start[1]);close(reply[0]);
 printf("updates,32,retained-credential-checks,32,sorted-gids,8224,checksum,%llu\n",(unsigned long long)checksum);fflush(stdout);
 execl("/bin/busybox","busybox","id","-G",NULL);return 9;
}
