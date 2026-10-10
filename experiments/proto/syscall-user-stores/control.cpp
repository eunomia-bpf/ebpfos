// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <fstream>
#include <string>
#include "abi.h"
static unsigned failures, cases;
static bpf_object *object;
static int map_fd, link_fd = -1, device = -1;
static unsigned long long task;
static bool compiled;
static unsigned long page_size;
static int load(const char *name, bool accepted)
{
 static char log[1 << 20]; memset(log, 0, sizeof(log));
 bpf_object_open_opts opts = {}; opts.sz = sizeof(opts);
 opts.kernel_log_buf = log; opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 auto *obj = bpf_object__open_file((std::string("/") + name + ".o").c_str(), &opts);
 if (libbpf_get_error(obj)) return -1;
 int err = bpf_object__load(obj);
 std::ofstream(std::string("/") + name + ".log") << log;
 printf("PX3_STORE_ADMISSION name=%s accepted=%u error=%d\n", name, !err, err);
 failures += (!err) != accepted;
 if (err) { bpf_object__close(obj); return -1; }
 auto *prog = bpf_object__next_program(obj, nullptr);
 bpf_prog_info info = {}; __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(bpf_program__fd(prog), &info, &size)) return -1;
 printf("PX3_STORE_PROGRAM name=%s type=%u insns=%u jit_bytes=%u\n", name, info.type, info.xlated_prog_len / 8, info.jited_prog_len);
 auto *map = bpf_object__find_map_by_name(obj, ".bss");
 if (!map || bpf_map__value_size(map) != sizeof(px3_state)) return -1;
 map_fd = bpf_map__fd(map); object = obj;
 link_fd = bpf_raw_tracepoint_open("sys_enter", bpf_program__fd(prog));
 return link_fd;
}
static px3_state invoke(void *address, bool faulting)
{
 px3_state state = {}; state.address = (unsigned long)address; state.task = task; state.armed = 1; state.uncopied = ~0U;
 if (faulting) {
  if (ioctl(device, PX3_COPY, &state)) { perror("copy"); failures++; }
 } else {
  __u32 key = 0;
  if (compiled) {
   if (bpf_map_update_elem(map_fd, &key, &state, 0)) { perror("arm map"); failures++; }
  } else if (ioctl(device, PX3_ARM, &state)) { perror("arm"); failures++; }
  auto tid = syscall(SYS_gettid);
  failures += tid != static_cast<long>(task & 0xffffffffULL);
  if (compiled) {
   if (bpf_map_lookup_elem(map_fd, &key, &state)) { perror("read map"); failures++; }
  } else if (ioctl(device, PX3_READ, &state)) { perror("read"); failures++; }
 }
 failures += state.calls != 1 || state.armed || state.task != task || state.changed_state || state.interrupt;
 return state;
}
static unsigned resident(void *page)
{
 unsigned char state = 0;
 if (mincore(page, page_size, &state)) { perror("mincore"); failures++; }
 return state & 1;
}
static void check(const char *name, unsigned char *address, unsigned char *inspect,
                  unsigned readable, int wanted_status, bool faulting, bool lazy = false)
{
 unsigned before = lazy ? resident(inspect) : 1;
 auto state = invoke(address, faulting);
 unsigned after = lazy ? resident(inspect) : 1;
 unsigned changed = 0, changed_mask = 0, wrong = 0;
 // Inspect only readable bytes, after the residency observation.
 for (unsigned i = 0; i < readable; i++) {
  if (inspect[i] == 0xa0 + i) { changed++; changed_mask |= 1U << i; }
  else if (inspect[i] != (lazy ? 0 : 0x55)) wrong++;
 }
 failures += state.status != wanted_status || wrong;
 if (!wanted_status) failures += changed != 16;
 if (lazy) failures += before || after != static_cast<unsigned>(faulting);
 if (faulting) failures += state.uncopied != (wanted_status ? 16 - changed : 0);
 printf("PX3_STORE_CASE name=%s method=%s readable=%u status=%d changed=%u changed_mask=%u wrong=%u uncopied=%u "
        "calls=%llu irq_disabled=%u interrupt=%u changed_state=%u resident_before=%u resident_after=%u\n",
        name, compiled ? "bpf" : faulting ? "faulting" : "nofault", readable, state.status, changed, changed_mask,
        wrong, state.uncopied, state.calls, state.irq_disabled, state.interrupt, state.changed_state, before, after);
 cases++;
}
int main(int argc, char **argv)
{
 if (argc != 2 || (strcmp(argv[1], "native") && strcmp(argv[1], "bpf"))) return 2;
 compiled = !strcmp(argv[1], "bpf");
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 task = (static_cast<unsigned long long>(getpid()) << 32) | syscall(SYS_gettid);
 page_size = sysconf(_SC_PAGESIZE);
 if (compiled) { load("direct", false); if (load("component", true) < 0) return 2; }
 else { device = open("/dev/px3-user-stores", O_RDWR); if (device < 0) return 2; }
 auto *pages = static_cast<unsigned char *>(mmap(nullptr, page_size*4, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0));
 auto *lazy = static_cast<unsigned char *>(mmap(nullptr, page_size, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0));
 if (pages == MAP_FAILED || lazy == MAP_FAILED) return 2;
 memset(pages, 0x55, page_size*3);
 if (mprotect(pages + page_size, page_size, PROT_READ) ||
     mprotect(pages + page_size*2, page_size, PROT_NONE) || munmap(pages + page_size*3, page_size)) return 2;
 for (unsigned mode = 0; mode < (compiled ? 1U : 2U); mode++) {
  bool faulting = mode == 1;
  memset(pages, 0x55, page_size);
  check("resident", pages, pages, 16, 0, faulting);
  check("null", nullptr, nullptr, 0, -EFAULT, faulting);
  check("readonly", pages+page_size, pages+page_size, 16, -EFAULT, faulting);
  check("protected", pages+page_size*2, nullptr, 0, -EFAULT, faulting);
  check("unmapped", pages+page_size*3, nullptr, 0, -EFAULT, faulting);
  for (unsigned prefix = 1; prefix < 16; prefix++) {
   memset(pages+page_size-16, 0x55, 16);
   check(("prefix"+std::to_string(prefix)).c_str(), pages+page_size-prefix, pages+page_size-prefix,
         16, -EFAULT, faulting);
  }
  if (madvise(lazy, page_size, MADV_DONTNEED)) return 2;
  check("untouched", lazy, lazy, 16, faulting ? 0 : -EFAULT, faulting, true);
 }
 printf("PX3_STORE_DONE implementation=%s cases=%u failures=%u\n", argv[1], cases, failures);
 if (link_fd >= 0) close(link_fd);
 if (device >= 0) close(device);
 if (object) bpf_object__close(object);
 munmap(pages, page_size*3); munmap(lazy, page_size);
 return failures ? 1 : 0;
}
