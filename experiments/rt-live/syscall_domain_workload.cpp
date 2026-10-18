// SPDX-License-Identifier: GPL-2.0-only
// Ordinary syscall callers exercise sleepable entry error/no-op paths.
#define _GNU_SOURCE
#include <sys/syscall.h>
#include <sys/mman.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
static unsigned failures;
static void check(const char *name,long value,long expected){
 std::printf("%s,%ld,%ld,%d\n",name,value,expected,value==expected);
 failures+=value!=expected;
}
static long result(long value){return value<0?-errno:value;}
int main(){
 for(unsigned round=0;round<8;++round){
  void *unmapped=mmap(nullptr,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(unmapped==MAP_FAILED||munmap(unmapped,4096))return 2;
  check("mlock",result(syscall(SYS_mlock,unmapped,4096)), -ENOMEM);
  check("mlock2",result(syscall(SYS_mlock2,unmapped,4096,0)), -ENOMEM);
  check("mprotect",result(syscall(SYS_mprotect,unmapped,4096,PROT_READ)), -ENOMEM);
  check("pkey-mprotect",result(syscall(SYS_pkey_mprotect,unmapped,4096,PROT_READ,-1)), -ENOMEM);
  check("readahead",result(syscall(SYS_readahead,-1,0,4096)), -EBADF);
  auto uid=getuid(),gid=getgid();
  check("setfsgid",result(syscall(SYS_setfsgid,gid)),gid);
  check("setfsuid",result(syscall(SYS_setfsuid,uid)),uid);
  check("setgid",result(syscall(SYS_setgid,gid)),0);
  check("setregid",result(syscall(SYS_setregid,-1,-1)),0);
  check("setresgid",result(syscall(SYS_setresgid,-1,-1,-1)),0);
  check("setresuid",result(syscall(SYS_setresuid,-1,-1,-1)),0);
  check("setreuid",result(syscall(SYS_setreuid,-1,-1)),0);
  check("settimeofday",result(syscall(SYS_settimeofday,reinterpret_cast<void*>(1),nullptr)), -EFAULT);
  check("setuid",result(syscall(SYS_setuid,uid)),0);
  check("tgkill",result(syscall(SYS_tgkill,getpid(),syscall(SYS_gettid),0)),0);
  check("tkill",result(syscall(SYS_tkill,syscall(SYS_gettid),0)),0);
  check("fallocate",result(syscall(SYS_fallocate,-1,0,0,4096)), -EBADF);
  check("fchown",result(syscall(SYS_fchown,-1,-1,-1)), -EBADF);
  check("fdatasync",result(syscall(SYS_fdatasync,-1)), -EBADF);
  check("fsync",result(syscall(SYS_fsync,-1)), -EBADF);
  check("ftruncate",result(syscall(SYS_ftruncate,-1,0)), -EBADF);
  check("sync-file-range",result(syscall(SYS_sync_file_range,-1,0,4096,0)), -EBADF);
 }
 return failures?1:0;
}
