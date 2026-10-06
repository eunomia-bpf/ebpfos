// SPDX-License-Identifier: GPL-2.0-only
// User-space workload: exercise proc dentries and real memfd seal/mmap paths.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
static void fail(const char *operation) { perror(operation); exit(1); }
static void map_check(int fd,int protection,int flags,int expected_errno) {
  errno=0;void *p=mmap(NULL,4096,protection,flags,fd,0);
  if(expected_errno) { if(p!=MAP_FAILED || errno!=expected_errno) fail("mmap expected failure"); }
  else { if(p==MAP_FAILED)fail("mmap"); if(protection&PROT_WRITE) *(volatile char *)p=7; if(munmap(p,4096))fail("munmap"); }
}
int main(void) {
  for(unsigned round=0;round<32;++round) {
    int fd=memfd_create("container-pilot",MFD_ALLOW_SEALING);
    if(fd<0)fail("memfd_create");
    if(ftruncate(fd,4096))fail("ftruncate");
    map_check(fd,PROT_READ|PROT_WRITE,MAP_SHARED,0);
    if(fcntl(fd,F_ADD_SEALS,F_SEAL_WRITE)<0)fail("F_ADD_SEALS");
    map_check(fd,PROT_READ,MAP_SHARED,0);
    map_check(fd,PROT_READ|PROT_WRITE,MAP_SHARED,EPERM);
    map_check(fd,PROT_READ|PROT_WRITE,MAP_PRIVATE,0);
    if(close(fd))fail("close memfd");
    int release[2];if(pipe(release))fail("pipe");pid_t pid=fork();if(pid<0)fail("fork");
    if(!pid) { close(release[1]);char byte;if(read(release[0],&byte,1)!=1)_exit(1);_exit(0); }
    close(release[0]);char path[80];snprintf(path,sizeof(path),"/proc/%ld/status",(long)pid);
    int proc=open(path,O_RDONLY);if(proc<0)fail("open proc status");
    if(write(release[1],"x",1)!=1)fail("release child");
    close(release[1]);
    int status;if(waitpid(pid,&status,0)!=pid || !WIFEXITED(status) || WEXITSTATUS(status))fail("waitpid");
    close(proc);struct stat st;errno=0;if(stat(path,&st)!=-1 || errno!=ENOENT)fail("dead proc status");
  }
  puts("proc dentry and memfd seal/mmap workload: PASS");return 0;
}
