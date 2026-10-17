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
static bool compiled, fixed;
static unsigned long page_size;
static bool load(const char *name)
{
 static char log[1 << 20]; memset(log, 0, sizeof(log));
 bpf_object_open_opts opts = {}; opts.sz = sizeof(opts);
 opts.kernel_log_buf = log; opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 auto *obj = bpf_object__open_file((std::string("/") + name + ".o").c_str(), &opts);
 if (libbpf_get_error(obj)) return false;
 int err = bpf_object__load(obj);
 std::ofstream(std::string("/") + name + ".log") << log;
 printf("PX3_STRING_ADMISSION name=%s accepted=%u error=%d\n", name, !err, err);
 if (err) { bpf_object__close(obj); return false; }
 auto *prog = bpf_object__next_program(obj, nullptr);
 bpf_prog_info info = {}; __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(bpf_program__fd(prog), &info, &size)) { bpf_object__close(obj); return false; }
 printf("PX3_STRING_PROGRAM name=%s type=%u insns=%u jit_bytes=%u\n", name, info.type, info.xlated_prog_len / 8, info.jited_prog_len);
 auto *map = bpf_object__find_map_by_name(obj, ".bss");
 if (!map || bpf_map__value_size(map) != sizeof(px3_state)) { bpf_object__close(obj); return false; }
 map_fd = bpf_map__fd(map); object = obj;
 link_fd = bpf_raw_tracepoint_open("sys_enter", bpf_program__fd(prog));
 return link_fd >= 0;
}
static px3_state invoke(void *address)
{
 px3_state state = {}; state.address = (unsigned long)address; state.task = task; state.armed = 1;
 __u32 key = 0;
 if (compiled) {
  if (bpf_map_update_elem(map_fd, &key, &state, 0)) { perror("arm map"); failures++; }
 } else if (ioctl(device, PX3_ARM, &state)) { perror("arm"); failures++; }
 auto tid = syscall(SYS_gettid);
 failures += tid != static_cast<long>(task & 0xffffffffULL);
 if (compiled) {
  if (bpf_map_lookup_elem(map_fd, &key, &state)) { perror("read map"); failures++; }
 } else if (ioctl(device, PX3_READ, &state)) { perror("read"); failures++; }
 return state;
}
static unsigned resident(void *page)
{
 unsigned char state = 0;
 if (mincore(page, page_size, &state)) { perror("mincore"); failures++; }
 return state & 1;
}
static void check(const char *name, unsigned char *address, unsigned readable, int source_nul, bool lazy = false)
{
 unsigned before = lazy ? resident(address) : 0;
 auto state = invoke(address);
 unsigned after = lazy ? resident(address) : 0;
 bool accessible = readable >= 16 && !lazy;
 int wanted = fixed ? (accessible ? 0 : -EFAULT) :
              lazy ? -EFAULT : source_nul >= 0 ? source_nul + 1 : accessible ? 16 : -EFAULT;
 unsigned errors = state.status != wanted || state.calls != 1 || state.armed || state.task != task;
 if (!compiled) errors += state.changed_state || state.interrupt || state.irq_disabled;
 if (lazy) errors += before || after;
 unsigned zeros = 0, copied = 0, untouched = 0, outside_changes = 0;
 char hex[65] = {};
 for (unsigned i = 0; i < 32; i++) {
  unsigned value = state.output[i]; snprintf(hex + i*2, 3, "%02x", value);
  if (i >= 16) { outside_changes += value != 0x55; continue; }
  zeros |= (value == 0) << i; copied |= (value == 0x61) << i; untouched |= (value == 0x55) << i;
  if (wanted < 0) {
   unsigned expected = compiled ? 0 : (i < readable && !lazy ? 0x61 : 0x55);
   errors += value != expected;
  } else if (fixed) {
   errors += value != (static_cast<int>(i) == source_nul ? 0U : 0x61U);
  } else {
   unsigned end = source_nul >= 0 ? source_nul : 15;
   if (i < end) errors += value != 0x61;
   else if (i == end) errors += value != 0;
   else errors += value != 0 && value != 0x55;
  }
 }
 errors += outside_changes; failures += errors;
 printf("PX3_STRING_CASE name=%s method=%s readable=%u source_nul=%d status=%d wanted=%d output=%s "
        "zero_mask=%u copied_mask=%u untouched_mask=%u outside_changes=%u errors=%u calls=%llu "
        "context_measured=%u irq_disabled=%u interrupt=%u changed_state=%u residency_measured=%u resident_before=%u resident_after=%u\n",
        name, compiled ? fixed ? "fixed" : "string" : "native", readable, source_nul, state.status, wanted, hex,
        zeros, copied, untouched, outside_changes, errors, state.calls, !compiled, state.irq_disabled, state.interrupt,
        state.changed_state, lazy, before, after);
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
 if (!compiled) { device = open("/dev/px3-user-strings", O_RDWR); if (device < 0) return 2; }
 for (unsigned mode = 0; mode < (compiled ? 2U : 1U); mode++) {
  fixed = mode == 1;
  if (compiled && !load(fixed ? "fixed" : "string")) return 2;
  // Finish object loading before creating the hole so loader mappings cannot reuse it.
  auto *pages = static_cast<unsigned char *>(mmap(nullptr, page_size*2, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0));
  auto *protected_page = static_cast<unsigned char *>(mmap(nullptr, page_size, PROT_NONE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0));
  auto *lazy = static_cast<unsigned char *>(mmap(nullptr, page_size, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0));
  if (pages == MAP_FAILED || protected_page == MAP_FAILED || lazy == MAP_FAILED) return 2;
  if (munmap(pages + page_size, page_size)) return 2;
  for (unsigned nul = 0; nul < 16; nul++) {
   memset(pages, 0x61, 32); pages[nul] = 0;
   check(("resident_nul"+std::to_string(nul)).c_str(), pages, 16, nul);
  }
  memset(pages, 0x61, 32); check("unterminated", pages, 16, -1);
  check("null", nullptr, 0, -1);
  check("protected", protected_page, 0, -1);
  check("unmapped", pages+page_size, 0, -1);
  for (unsigned prefix = 1; prefix < 16; prefix++) {
   memset(pages+page_size-16, 0x61, 16); pages[page_size-1] = 0;
   check(("boundary_nul"+std::to_string(prefix)).c_str(), pages+page_size-prefix, prefix, prefix-1);
   pages[page_size-1] = 0x61;
   check(("boundary_fault"+std::to_string(prefix)).c_str(), pages+page_size-prefix, prefix, -1);
  }
  if (madvise(lazy, page_size, MADV_DONTNEED)) return 2;
  check("untouched", lazy, 16, -1, true);
  munmap(pages, page_size); munmap(protected_page, page_size); munmap(lazy, page_size);
  if (compiled) { close(link_fd); link_fd = -1; bpf_object__close(object); object = nullptr; }
 }
 printf("PX3_STRING_DONE implementation=%s cases=%u failures=%u\n", argv[1], cases, failures);
 if (device >= 0) close(device);
 return failures ? 1 : 0;
}
