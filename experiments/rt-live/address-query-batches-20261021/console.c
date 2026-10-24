// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"mapping case %u check %u errno %d\n",index,checks,errno); return 1; } } while (0)
static int zero(const unsigned char *p,unsigned size) { for(unsigned i=0;i<size;i++)if(p[i])return 0;return 1; }
int main(void) {
 struct rlimit core={0};if(setrlimit(RLIMIT_CORE,&core))return 2;
 puts("case,checks,errors,fault_signal,replacement_zero,shared_byte,protect_errno,unmap_errno,map_errno");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;unsigned char *p=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  CHECK(p!=MAP_FAILED);CHECK(zero(p,12288));p[0]=11;p[4096]=22;p[8192]=33;
  CHECK(mprotect(p+4096,4096,PROT_NONE)==0);
  pid_t child=fork();CHECK(child>=0);
  if(!child) {
   struct sigaction action={.sa_handler=SIG_DFL};sigset_t mask;sigemptyset(&action.sa_mask);sigemptyset(&mask);sigaddset(&mask,SIGSEGV);
   if(sigaction(SIGSEGV,&action,NULL)||sigprocmask(SIG_UNBLOCK,&mask,NULL))_exit(3);
   volatile unsigned char byte=p[4096];(void)byte;_exit(4);
  }
  int status;CHECK(waitpid(child,&status,0)==child&&WIFSIGNALED(status)&&WTERMSIG(status)==SIGSEGV);
  CHECK(mprotect(p+4096,4096,PROT_READ|PROT_WRITE)==0);CHECK(p[0]==11&&p[4096]==22&&p[8192]==33);
  CHECK(munmap(p+4096,4096)==0);
  unsigned char *replacement=mmap(p+4096,4096,PROT_READ|PROT_WRITE,MAP_FIXED|MAP_SHARED|MAP_ANONYMOUS,-1,0);
  CHECK(replacement==p+4096);CHECK(zero(replacement,4096));CHECK(p[0]==11&&p[8192]==33);
  unsigned char marker=71+index;child=fork();CHECK(child>=0);
  if(!child){replacement[0]=marker;p[0]=99;_exit(0);}
  CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
  CHECK(replacement[0]==marker&&p[0]==11&&p[8192]==33);
  errno=0;int rc=mprotect(p+1,4096,PROT_READ),protect_error=errno;CHECK(rc==-1&&protect_error==EINVAL);
  errno=0;rc=munmap(p+1,4096);int unmap_error=errno;CHECK(rc==-1&&unmap_error==EINVAL);
  errno=0;void *bad=mmap(p+1,4096,PROT_READ,MAP_FIXED|MAP_PRIVATE|MAP_ANONYMOUS,-1,0);int map_error=errno;CHECK(bad==MAP_FAILED&&map_error==EINVAL);
  CHECK(replacement[0]==marker&&p[0]==11&&p[8192]==33);CHECK(munmap(p,12288)==0);
  printf("%u,%u,0,%d,1,%u,%d,%d,%d\n",index,checks,SIGSEGV,marker,protect_error,unmap_error,map_error);
 }
 return 0;
}
