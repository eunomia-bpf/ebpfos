// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if(!(x)) {fprintf(stderr,"credential arrival case %u check %u errno %d\n",index,checks,errno);return 1;} } while(0)
static int child(unsigned index,int output) {
 unsigned checks=0;uid_t u=10000+index*3,a,b,c;gid_t g=20000+index*3,d,e,f;
 CHECK(setresgid(g,g+1,g+2)==0);CHECK(setresuid(u,u+1,u+2)==0);
 CHECK(syscall(SYS_getuid)==u);CHECK(syscall(SYS_geteuid)==u+1);CHECK(syscall(SYS_getgid)==g);CHECK(syscall(SYS_getegid)==g+1);
 CHECK(getresuid(&a,&b,&c)==0&&a==u&&b==u+1&&c==u+2);CHECK(getresgid(&d,&e,&f)==0&&d==g&&e==g+1&&f==g+2);
 CHECK(setresgid(-1,g+2,-1)==0);CHECK(setresuid(-1,u+2,-1)==0);
 CHECK(syscall(SYS_getuid)==u);CHECK(syscall(SYS_geteuid)==u+2);CHECK(syscall(SYS_getgid)==g);CHECK(syscall(SYS_getegid)==g+2);
 CHECK(getresuid(&a,&b,&c)==0&&a==u&&b==u+2&&c==u+2);CHECK(getresgid(&d,&e,&f)==0&&d==g&&e==g+2&&f==g+2);
 return write(output,&checks,sizeof(checks))!=sizeof(checks);
}
int main(void) {
 puts("case,parent_checks,child_checks,errors,uid_paths,gid_paths,parent_unchanged");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0,reported=0;CHECK(syscall(SYS_getuid)==0);CHECK(syscall(SYS_geteuid)==0);CHECK(syscall(SYS_getgid)==0);CHECK(syscall(SYS_getegid)==0);
  int fds[2];CHECK(pipe(fds)==0);pid_t pid=fork();CHECK(pid>=0);
  if(!pid){close(fds[0]);_exit(child(index,fds[1]));}
  CHECK(close(fds[1])==0);CHECK(read(fds[0],&reported,sizeof(reported))==sizeof(reported));CHECK(close(fds[0])==0);int status;
  CHECK(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&!WEXITSTATUS(status));CHECK(reported==16);
  CHECK(syscall(SYS_getuid)==0);CHECK(syscall(SYS_geteuid)==0);CHECK(syscall(SYS_getgid)==0);CHECK(syscall(SYS_getegid)==0);
  printf("%u,%u,%u,0,2,2,1\n",index,checks,reported);
 }
 return 0;
}
