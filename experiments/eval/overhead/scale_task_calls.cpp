// SPDX-License-Identifier: GPL-2.0-only
// Matched ordinary syscall windows. CLOCK_MONOTONIC brackets include the
// syscall entry/exit, argument moves, return recording and loop, in both arms.
#include <array>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/syscall.h>
#include <sched.h>
#include <time.h>
#include <unistd.h>

static uint64_t now() {
 timespec t{}; if (clock_gettime(CLOCK_MONOTONIC, &t)) std::abort();
 return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;
}
struct Case { const char *name, *fixture; long number, args[6], result; int error; unsigned output_bytes = 0; };
struct Result { long value; int error; };
static Result invoke(const Case &c) {
 errno = 0; long value = syscall(c.number,c.args[0],c.args[1],c.args[2],c.args[3],c.args[4],c.args[5]);
 return {value,errno};
}
int main() {
 // The fixed user mapping gives both arms identical addresses and bytes.
 constexpr long address = 0x5000000000L;
 auto *page = mmap((void*)address,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
 if (page != (void*)address) return 2;
 memset(page,37,4096);
 int file = open("/tmp/scale-task-file",O_RDWR|O_CREAT|O_TRUNC,0600);
 if (file < 0 || ftruncate(file,4096) || dup2(file,200) != 200) return 3;
 if (file != 200) close(file);
 // The host's older libc headers omit mseal; the image's x86-64 syscall table
 // assigns 462. Invalid flags reject before changing the fixed mapping.
 constexpr long mseal_number = 462;
 const long expected_personality = getenv("SCALE_FIXED_ADDRESSES") ? ADDR_NO_RANDOMIZE : 0;
 const long expected_groups = syscall(SYS_getgroups,0,nullptr);
 if(expected_groups < 0) return 3;
 const Case cases[] = {
  {"__x64_sys_setfsgid","root_noop",SYS_setfsgid,{0},0,0},
  {"__x64_sys_setfsuid","root_noop",SYS_setfsuid,{0},0,0},
  {"__x64_sys_setgid","root_noop",SYS_setgid,{0},0,0},
  {"__x64_sys_setregid","root_noop",SYS_setregid,{0,0},0,0},
  {"__x64_sys_setresgid","root_noop",SYS_setresgid,{0,0,0},0,0},
  {"__x64_sys_setresuid","root_noop",SYS_setresuid,{0,0,0},0,0},
  {"__x64_sys_setreuid","root_noop",SYS_setreuid,{0,0},0,0},
  {"__x64_sys_setuid","root_noop",SYS_setuid,{0},0,0},
  {"__x64_sys_tgkill","missing_tid_signal_zero",SYS_tgkill,{1,2147483647,0},-1,ESRCH},
  {"__x64_sys_tkill","missing_tid_signal_zero",SYS_tkill,{2147483647,0},-1,ESRCH},
  {"__x64_sys_settimeofday","null_inputs_no_clock_change",SYS_settimeofday,{0,0},0,0},
  {"__x64_sys_mlock","already_locked_page",SYS_mlock,{address,4096},0,0},
  {"__x64_sys_mlock2","already_locked_page",SYS_mlock2,{address,4096,1},0,0},
  {"__x64_sys_mprotect","same_page_permissions",SYS_mprotect,{address,4096,PROT_READ|PROT_WRITE},0,0},
  {"__x64_sys_pkey_mprotect","same_page_permissions",SYS_pkey_mprotect,{address,4096,PROT_READ|PROT_WRITE,-1},0,0},
  {"__x64_sys_ftruncate","same_file_length",SYS_ftruncate,{200,4096},0,0},
  {"__x64_sys_fchown","same_file_owner",SYS_fchown,{200,0,0},0,0},
  {"__x64_sys_fsync","ramfs_file",SYS_fsync,{200},0,0},
  {"__x64_sys_fdatasync","ramfs_file",SYS_fdatasync,{200},0,0},
  {"__x64_sys_fallocate","invalid_fd",SYS_fallocate,{-1,0,0,4096},-1,EBADF},
  {"__x64_sys_readahead","invalid_fd",SYS_readahead,{-1,0,4096},-1,EBADF},
  {"__x64_sys_sync_file_range","invalid_fd",SYS_sync_file_range,{-1,0,4096,0},-1,EBADF},
  {"__x64_sys_dup3","invalid_fd",SYS_dup3,{-1,201,0},-1,EBADF},
  {"__x64_sys_mseal","invalid_flags_no_mapping_change",mseal_number,{address,4096,1},-1,EINVAL},
  {"__x64_sys_munmap","unaligned_address_no_mapping_change",SYS_munmap,{address+1,4096},-1,EINVAL},
  {"__x64_sys_getuid","root_identity",SYS_getuid,{0},0,0},
  {"__x64_sys_geteuid","root_identity",SYS_geteuid,{0},0,0},
  {"__x64_sys_getgid","root_identity",SYS_getgid,{0},0,0},
  {"__x64_sys_getegid","root_identity",SYS_getegid,{0},0,0},
  {"__x64_sys_getresuid","null_outputs",SYS_getresuid,{0,0,0},-1,EFAULT},
  {"__x64_sys_getresgid","null_outputs",SYS_getresgid,{0,0,0},-1,EFAULT},
  {"__x64_sys_getresuid","root_outputs",SYS_getresuid,{address,address+4,address+8},0,0,12},
  {"__x64_sys_getresgid","root_outputs",SYS_getresgid,{address,address+4,address+8},0,0,12},
  {"__x64_sys_getcpu","optional_outputs_omitted",SYS_getcpu,{0,0,0},0,0},
  {"__x64_sys_getgroups","group_count_query",SYS_getgroups,{0,0},expected_groups,0},
  {"__x64_sys_time","invalid_output",SYS_time,{1},-1,EFAULT},
  {"__x64_sys_ioperm","configured_unavailable",SYS_ioperm,{0,0,0},-1,ENOSYS},
  {"__x64_sys_iopl","configured_unavailable",SYS_iopl,{0},-1,ENOSYS},
  {"__x64_sys_personality","query_unchanged",SYS_personality,{0xffffffffUL},expected_personality,0},
  {"__x64_sys_sched_get_priority_max","fifo_policy",SYS_sched_get_priority_max,{SCHED_FIFO},99,0},
  {"__x64_sys_sched_get_priority_min","fifo_policy",SYS_sched_get_priority_min,{SCHED_FIFO},1,0},
  {"__x64_sys_unshare","zero_flags",SYS_unshare,{0},0,0}
 };
 FILE *out = fopen("/output/syscall-windows.csv","a"); if (!out) return 4;
 if (ftell(out) == 0) fputs("window,function,fixture,batch,calls,begin_ns,end_ns,empty_begin_ns,empty_end_ns,arg0,arg1,arg2,arg3,arg4,arg5,result,errno,errors\n",out);
 unsigned window = getenv("SCALE_WINDOW") ? strtoul(getenv("SCALE_WINDOW"),nullptr,10) : 0;
 unsigned errors = 0, index = 0;
 for (auto &c : cases) {
  auto output_error = [&] {
   if(!c.output_bytes) return false;
   for(unsigned i=0;i<4096;++i)
    if(((unsigned char*)page)[i] != (i<c.output_bytes?0:37)) return true;
   return false;
  };
  for (unsigned i = 0; i < 64; ++i) { auto v=invoke(c); errors += v.value!=c.result || v.error!=c.error; }
  errors += output_error();
  for (unsigned batch = 0; batch < 8; ++batch) {
   if(c.output_bytes) memset(page,37,4096);
   unsigned count = ((batch+index+window)&1) ? 64 : 256;
   std::array<Result,256> values{};
   volatile long empty_values[256];
   uint64_t begin=0,end=0,empty_begin=0,empty_end=0;
   auto empty = [&] { empty_begin=now(); for(unsigned i=0;i<count;++i) empty_values[i]=i; empty_end=now(); };
   if ((batch+window)&1) empty();
   begin=now(); for(unsigned i=0;i<count;++i) values[i]=invoke(c); end=now();
   if (!((batch+window)&1)) empty();
   unsigned failed=0;
   for(unsigned i=0;i<count;++i) failed += values[i].value!=c.result || values[i].error!=c.error;
   failed += output_error();
   errors += failed;
   fprintf(out,"%u,%s,%s,%u,%u,%llu,%llu,%llu,%llu",window,c.name,c.fixture,batch,count,
    (unsigned long long)begin,(unsigned long long)end,(unsigned long long)empty_begin,(unsigned long long)empty_end);
   for(auto a:c.args) fprintf(out,",%ld",a);
   fprintf(out,",%ld,%d,%u\n",c.result,c.error,failed);
  }
  printf("%s %s return=%ld errno=%d; 64 warmups and 1280 timed results checked\n",c.name,c.fixture,c.result,c.error);
  if(c.output_bytes) memset(page,37,4096);
  ++index;
 }
 if (fclose(out)) ++errors;
 for(unsigned i=0;i<4096;++i) errors += ((unsigned char*)page)[i]!=37;
 if (munlock(page,4096) || munmap(page,4096) || close(200) || unlink("/tmp/scale-task-file")) ++errors;
 printf("taskcalls functions=%u errors=%u; bytes and cleanup checked\n",index,errors);
 return errors ? 1 : 0;
}
