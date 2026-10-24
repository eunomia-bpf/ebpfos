// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"restart case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
int main(void){
 unsigned char *guard=mmap(NULL,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(guard==MAP_FAILED)return 2;
 puts("case,checks,errors,restart_errno,socket_errno,socketpair_errno,epoll_errno,eventfd_errno,signalfd_errno,unknown_errno,guard_bytes");
 for(unsigned index=0;index<64;index++){
  unsigned checks=0;unsigned char bytes[64];memset(bytes,0xa5,sizeof(bytes));
  errno=0;long result=syscall(SYS_restart_syscall);int restart=errno;CHECK(result==-1&&restart==EINTR);
  errno=0;result=syscall(SYS_socket,-1,-1,-1);int socket_error=errno;CHECK(result==-1&&socket_error==ENOSYS);
  errno=0;result=syscall(SYS_socketpair,-1,-1,-1,bytes+16);int pair_error=errno;CHECK(result==-1&&pair_error==ENOSYS);
  for(unsigned j=0;j<64;j++)CHECK(bytes[j]==0xa5);
  errno=0;result=syscall(SYS_epoll_create1,~0U);int epoll_error=errno;CHECK(result==-1&&epoll_error==ENOSYS);
  errno=0;result=syscall(SYS_eventfd2,~0U,~0U);int event_error=errno;CHECK(result==-1&&event_error==ENOSYS);
  errno=0;result=syscall(SYS_signalfd4,-1,guard,8,~0U);int signal_error=errno;CHECK(result==-1&&signal_error==ENOSYS);
  errno=0;result=syscall(0x7fffffffU,guard,guard,guard,guard,guard,guard);int unknown=errno;CHECK(result==-1&&unknown==ENOSYS);
  CHECK(mprotect(guard,4096,PROT_READ|PROT_WRITE)==0);unsigned char aggregate=0;for(unsigned j=0;j<4096;j++)aggregate|=guard[j];CHECK(!aggregate);CHECK(mprotect(guard,4096,PROT_NONE)==0);
  printf("%u,%u,0,%d,%d,%d,%d,%d,%d,%d,4096\n",index,checks,restart,socket_error,pair_error,epoll_error,event_error,signal_error,unknown);
 }
 return munmap(guard,4096)?3:0;
}
