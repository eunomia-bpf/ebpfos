// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"descriptor case %u check %u errno %d\n",index,checks,errno);return 1; } } while (0)
#ifndef F_GET_RW_HINT
#define F_GET_RW_HINT 1035
#endif
int main(void) {
 int map=bpf_map_create(BPF_MAP_TYPE_ARRAY,"rt_fd_state",sizeof(uint32_t),sizeof(uint64_t),1,NULL);if(map<0)return 2;
 puts("case,checks,errors,path_flags,duplicate_flags,setfl_errno,getown_errno,command_errno,minimum_errno,anonymous_type,chmod_errno,chown_errno,closed_errno");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;const char *name="/tmp/rt-descriptor-state";int regular=open(name,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(regular>=0);int path=open(name,O_PATH|O_CLOEXEC);CHECK(path>=0);
  CHECK(fcntl(path,F_GETFD)==FD_CLOEXEC);CHECK(fcntl(path,F_SETFD,0)==0);CHECK(fcntl(path,F_GETFD)==0);
  int other=fcntl(path,F_DUPFD_CLOEXEC,64);CHECK(other>=64);CHECK(fcntl(other,F_GETFD)==FD_CLOEXEC);CHECK((fcntl(path,F_GETFL)&O_PATH)==O_PATH);
  errno=0;int rc=fcntl(path,F_SETFL,O_NONBLOCK),setfl_error=errno;CHECK(rc==-1&&setfl_error==EBADF);
  errno=0;rc=fcntl(path,F_GETOWN);int getown_error=errno;CHECK(rc==-1&&getown_error==EBADF);errno=0;CHECK(fcntl(path,F_SETOWN,0)==-1&&errno==EBADF);
  uint64_t hint=0;errno=0;CHECK(fcntl(path,F_GET_RW_HINT,&hint)==-1&&errno==EBADF&&hint==0);
  errno=0;rc=fcntl(path,0x7fffffff,0);int command_error=errno;CHECK(rc==-1&&command_error==EBADF);
  errno=0;rc=fcntl(path,F_DUPFD,-1);int minimum_error=errno;CHECK(rc==-1&&minimum_error==EINVAL);
  unsigned char expected=index+1,byte=0;CHECK(write(regular,&expected,1)==1);CHECK(pread(regular,&byte,1,0)==1&&byte==expected);errno=0;CHECK(read(path,&byte,1)==-1&&errno==EBADF);
  struct stat st;CHECK(fstat(map,&st)==0&&(st.st_mode&S_IFMT)==0);errno=0;rc=fchmod(map,0600);int chmod_error=errno;CHECK(rc==-1&&chmod_error==EOPNOTSUPP);
  errno=0;rc=fchown(map,getuid(),getgid());int chown_error=errno;CHECK(rc==-1&&chown_error==EOPNOTSUPP);
  CHECK(unlink(name)==0);CHECK(fstat(regular,&st)==0&&st.st_nlink==0&&st.st_size==1);CHECK(fcntl(path,F_GETFD)==0);CHECK(close(path)==0);
  errno=0;rc=fcntl(path,F_GETFD);int closed_error=errno;CHECK(rc==-1&&closed_error==EBADF);CHECK(close(other)==0);CHECK(close(regular)==0);
  printf("%u,%u,0,0,1,%d,%d,%d,%d,0,%d,%d,%d\n",index,checks,setfl_error,getown_error,command_error,minimum_error,chmod_error,chown_error,closed_error);
 }
 return close(map)?3:0;
}
