// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include "abi.h"
static unsigned failures, cases, prefix_differences;
static bpf_object *objects[4];
static int load(const char *name, bool accepted, unsigned flags = BPF_F_SLEEPABLE)
{
 static char log[1 << 20];
 memset(log, 0, sizeof(log));
 bpf_object_open_opts opts = {};
 opts.sz = sizeof(opts); opts.kernel_log_buf = log;
 opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 auto *object = bpf_object__open_file((std::string("/")+name+".o").c_str(), &opts);
 if (libbpf_get_error(object)) return -1;
 auto *prog = bpf_object__next_program(object, nullptr);
 bpf_program__set_flags(prog, flags);
 int err = bpf_object__load(object);
 std::ofstream(std::string("/")+name+".log") << log;
 printf("PX3_USER_ADMISSION name=%s accepted=%u error=%d\n", name, !err, err);
 if ((!err) != accepted) ++failures;
 if (err) { bpf_object__close(object); return -1; }
 int fd = bpf_program__fd(prog);
 bpf_prog_info info = {}; unsigned size = sizeof(info);
 if (bpf_obj_get_info_by_fd(fd, &info, &size)) ++failures;
 printf("PX3_USER_PROGRAM name=%s type=%u insns=%u jit_bytes=%u\n",
        name, info.type, info.xlated_prog_len/8, info.jited_prog_len);
 static unsigned index;
 objects[index++] = object;
 return fd;
}
static command call(int device, int prog, unsigned mode, const void *address,
                    unsigned bytes=sizeof(entry))
{
 command request = {};
 request.entry.address = (unsigned long)address;
 request.entry.value = ~0ULL;
 request.entry.uncopied = ~0U;
 request.mode = mode; request.program_fd = prog; request.context_bytes = bytes;
 errno = 0;
 int err = ioctl(device, PX3_USER_INVOKE, &request);
 if (bytes < sizeof(entry)) {
  printf("PX3_USER_EXTENT bytes=%u result=%d errno=%d\n", bytes, err, errno);
  if (err != -1 || errno != EINVAL) ++failures;
 } else if (err) { perror("invoke"); ++failures; }
 return request;
}
static unsigned resident(void *page, unsigned long size)
{
 unsigned char state = 0;
 if (mincore(page, size, &state)) { perror("mincore"); ++failures; }
 return state & 1;
}
static void check(int device, int faulting, int nofault, const char *name,
                  void *address, int wanted_status, unsigned long long wanted,
                  unsigned wanted_uncopied, bool prefix)
{
 unsigned long long identity = ((unsigned long long)getpid()<<32) | syscall(SYS_gettid);
 for (unsigned mode = 0; mode < 4; ++mode) {
  auto r = call(device, mode < 2 ? faulting : nofault, mode, address);
  unsigned long long expected = prefix && mode != 0 ? 0 : wanted;
  if (r.entry.value != expected || r.entry.status != wanted_status ||
      r.entry.task != identity || (mode == 0 && r.entry.uncopied != wanted_uncopied))
   ++failures;
  if (prefix && mode == 1 && r.entry.value != wanted) ++prefix_differences;
  ++cases;
  printf("PX3_USER_CASE name=%s mode=%u status=%d value=%016llx uncopied=%u task=%llx\n",
         name, mode, r.entry.status, (unsigned long long)r.entry.value,
         r.entry.uncopied, (unsigned long long)r.entry.task);
 }
}
int main()
{
 int faulting = load("faulting", true), nofault = load("nofault", true);
 load("direct", false);
 load("nonsleep", false, 0);
 if (faulting < 0 || nofault < 0) return 2;
 int device = open("/dev/px3-user-memory", O_RDWR);
 if (device < 0) { perror("open"); return 2; }
 unsigned long size = sysconf(_SC_PAGESIZE);
 auto *pages = (unsigned char *)mmap(nullptr, size*3, PROT_READ|PROT_WRITE,
                          MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
 if (pages == MAP_FAILED) return 2;
 memset(pages, 0, size);
 const unsigned long long word = 0xfedcba9876543210ULL;
 memcpy(pages, &word, 8);
 if (mprotect(pages+size, size, PROT_NONE)) return 2;
 if (munmap(pages+size*2, size)) return 2;
 check(device, faulting, nofault, "resident", pages, 0, word, 0, false);
 check(device, faulting, nofault, "null", nullptr, -EFAULT, 0, 8, false);
 check(device, faulting, nofault, "protected", pages+size, -EFAULT, 0, 8, false);
 check(device, faulting, nofault, "unmapped", pages+size*2, -EFAULT, 0, 8, false);
 for (unsigned prefix = 1; prefix <= 7; ++prefix) {
  unsigned long long value = 0;
  for (unsigned i = 0; i < prefix; ++i) {
   pages[size-prefix+i] = 0xa1+i;
   value |= (unsigned long long)(0xa1+i) << (8*i);
  }
  check(device, faulting, nofault, ("prefix"+std::to_string(prefix)).c_str(),
        pages+size-prefix, -EFAULT, value, 8-prefix, true);
 }
 auto *untouched = mmap(nullptr, size, PROT_READ|PROT_WRITE,
                         MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
 if (untouched == MAP_FAILED) return 2;
 for (unsigned mode = 0; mode < 4; ++mode) {
  if (madvise(untouched, size, MADV_DONTNEED)) return 2;
  unsigned before = resident(untouched, size);
  auto r = call(device, mode < 2 ? faulting : nofault, mode, untouched);
  unsigned after = resident(untouched, size);
  int status = mode < 2 ? 0 : -EFAULT;
  if (before || after != (mode < 2) || r.entry.status != status || r.entry.value)
   ++failures;
  ++cases;
  printf("PX3_USER_LAZY mode=%u resident_before=%u resident_after=%u status=%d value=%llx\n",
         mode, before, after, r.entry.status, (unsigned long long)r.entry.value);
 }
 call(device, faulting, 1, pages, 8);
 printf("PX3_USER_DONE cases=%u expected_prefix_differences=%u failures=%u\n",
        cases, prefix_differences, failures);
 munmap(pages, size*2); munmap(untouched, size); close(device);
 for (auto *object : objects) if (object) bpf_object__close(object);
 return failures ? 1 : 0;
}
