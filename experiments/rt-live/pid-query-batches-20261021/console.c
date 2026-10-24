// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>
struct result {unsigned checks,errors;int first_error;};
#define CHILD_CHECK(x) do {result.checks++;if(!(x)){result.errors++;if(!result.first_error)result.first_error=errno?errno:-1;}}while(0)
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"pid query case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
static void child(int report,int release,pid_t parent,pid_t group,pid_t session,int second) {
 struct result result={0}; pid_t me=getpid();
 CHILD_CHECK(getppid()==parent); CHILD_CHECK(getpgid(0)==getpgid(parent)); CHILD_CHECK(getsid(0)==session);
 if(!second) {
  CHILD_CHECK(setpgid(0,0)==0); CHILD_CHECK(getpgrp()==me); CHILD_CHECK(getpgid(me)==me); CHILD_CHECK(getsid(me)==session);
  errno=0;pid_t rc=setsid();int error=errno;CHILD_CHECK(rc==-1&&error==EPERM);
 }else {
  CHILD_CHECK(setpgid(0,group)==0); CHILD_CHECK(getpgrp()==group); CHILD_CHECK(getpgid(group)==group); CHILD_CHECK(getsid(group)==session);
  CHILD_CHECK(setsid()==me); CHILD_CHECK(getpgrp()==me); CHILD_CHECK(getsid(0)==me);
  errno=0;int rc=setpgid(0,group),error=errno;CHILD_CHECK(rc==-1&&error==EPERM);
 }
 CHILD_CHECK(getppid()==parent);
 if(write(report,&result,sizeof(result))!=sizeof(result))_exit(2);
 char byte;if(read(release,&byte,1)!=1)_exit(3);
 _exit(result.errors?1:0);
}
int main(void) {
 puts("case,checks,errors,leader_checks,session_checks,leader_errors,session_errors,dead_group_errno,dead_session_errno,parent_group_preserved,parent_session_preserved");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;pid_t parent=getpid(),group=getpgrp(),session=getsid(0);CHECK(parent>0&&group>=0&&session>=0);
  if(index==0&&(!group||!session))fprintf(stderr,"pid query initial parent %ld group %ld session %ld (zero group/session IDs are valid)\n",(long)parent,(long)group,(long)session);
  int report1[2],release1[2],report2[2],release2[2];CHECK(pipe(report1)==0);CHECK(pipe(release1)==0);CHECK(pipe(report2)==0);CHECK(pipe(release2)==0);
  pid_t first=fork();CHECK(first>=0);
  if(first==0){close(report1[0]);close(release1[1]);child(report1[1],release1[0],parent,group,session,0);}
  CHECK(close(report1[1])==0);CHECK(close(release1[0])==0);struct result leader;
  CHECK(read(report1[0],&leader,sizeof(leader))==sizeof(leader));CHECK(leader.errors==0);
  CHECK(getpgid(first)==first);CHECK(getsid(first)==session);
  pid_t second=fork();CHECK(second>=0);
  if(second==0){close(report2[0]);close(release2[1]);child(report2[1],release2[0],parent,first,session,1);}
  CHECK(close(report2[1])==0);CHECK(close(release2[0])==0);struct result separate;
  CHECK(read(report2[0],&separate,sizeof(separate))==sizeof(separate));CHECK(separate.errors==0);
  CHECK(getpgid(second)==second);CHECK(getsid(second)==second);CHECK(getpgid(first)==first);CHECK(getsid(first)==session);
  CHECK(getpgrp()==group);CHECK(getsid(0)==session);
  CHECK(write(release1[1],"x",1)==1);int status;CHECK(waitpid(first,&status,0)==first&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  errno=0;pid_t rc=getpgid(first);int dead_group=errno;CHECK(rc==-1&&dead_group==ESRCH);
  CHECK(getpgid(second)==second&&getsid(second)==second);
  CHECK(write(release2[1],"x",1)==1);CHECK(waitpid(second,&status,0)==second&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  errno=0;rc=getsid(second);int dead_session=errno;CHECK(rc==-1&&dead_session==ESRCH);
  CHECK(getpgrp()==group&&getsid(0)==session);
  CHECK(close(report1[0])==0);CHECK(close(release1[1])==0);CHECK(close(report2[0])==0);CHECK(close(release2[1])==0);
  printf("%u,%u,0,%u,%u,%u,%u,%d,%d,1,1\n",index,checks,leader.checks,separate.checks,leader.errors,separate.errors,dead_group,dead_session);
 }
 return 0;
}
