// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"

static const char *names[] = {"status", "admitted", "zero", "sentinel", "unchanged"};
static bpf_object *objects[5];
static bpf_link *links[5];
static bool save_machine(int fd, const std::string &path, const bpf_prog_info &initial)
{
 std::vector<unsigned char> translated(initial.xlated_prog_len), jit(initial.jited_prog_len);
 bpf_prog_info info = {};
 info.xlated_prog_len = translated.size();
 info.xlated_prog_insns = reinterpret_cast<unsigned long>(translated.data());
 info.jited_prog_len = jit.size();
 info.jited_prog_insns = reinterpret_cast<unsigned long>(jit.data());
 __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(fd, &info, &size)) return false;
 std::ofstream file(path + "-machine.log");
 const char *hex = "0123456789abcdef";
 file << "TRANSLATED ";
 for (auto byte : translated) file << hex[byte >> 4] << hex[byte & 15];
 file << "\nJIT ";
 for (auto byte : jit) file << hex[byte >> 4] << hex[byte & 15];
 file << '\n';
 return static_cast<bool>(file);
}
int main()
{
 static char log[8 << 20];
 for (unsigned i = 0; i < 5; i++) {
  log[0] = 0;
  bpf_object_open_opts opts = {};
  opts.sz = sizeof(opts); opts.kernel_log_buf = log;
  opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
  std::string path = std::string("/") + names[i];
  auto *object = bpf_object__open_file((path + ".o").c_str(), &opts);
  if (libbpf_get_error(object)) return 2;
  int err = bpf_object__load(object);
  std::ofstream(path + ".log") << log;
  printf("PX3_STORE_ADMIT name=%s error=%d\n", names[i], err);
  if (err) return 2;
  objects[i] = object;
  auto *program = bpf_object__next_program(object, nullptr);
  links[i] = bpf_program__attach_raw_tracepoint(program, "px3_fault_store_tp");
  if (libbpf_get_error(links[i])) return 2;
  bpf_prog_info info = {};
  __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  if (!save_machine(bpf_program__fd(program), path, info)) return 2;
  printf("PX3_STORE_PROGRAM name=%s insns=%u jit_bytes=%u\n", names[i],
         info.xlated_prog_len / 8, info.jited_prog_len);
 }
 int fd = open("/dev/px3-fault-store", O_RDWR);
 px3_request native = {};
 if (fd < 0 || ioctl(fd, PX3_RUN, &native)) return 2;
 unsigned unexpected = native.failures + !native.mapped + !native.guard_unmapped;
 printf("PX3_STORE_MAPPING mapped=%u guard_unmapped=%u native_failures=%u\n",
        native.mapped, native.guard_unmapped, native.failures);
 for (unsigned i = 0; i < PX3_CASES; i++) {
  const auto &n = native.native.cell[i];
  unexpected += n.calls != PX3_CALLS || n.disagree || n.writes != (i < 4 ? PX3_CALLS : 0);
  printf("PX3_STORE_NATIVE index=%u calls=%llu writes=%llu destination=%llx value=%llx status=%lld disagree=%llu\n",
         i, n.calls, n.writes, n.destination, n.value, n.status, n.disagree);
 }
 unsigned total_calls = 0, source_disagree = 0, missed_stores = 0, extra_stores = 0;
 for (unsigned v = 0; v < 5; v++) {
  auto *map = bpf_object__find_map_by_name(objects[v], ".bss");
  if (!map || bpf_map__value_size(map) != sizeof(px3_compiled)) return 2;
  unsigned key = 0;
  px3_compiled compiled = {};
  if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &compiled)) return 2;
  for (unsigned i = 0; i < PX3_CASES; i++) {
   const auto &c = compiled.cell[i];
   const auto &n = native.native.cell[i];
   __u64 value = n.status ? 0 : n.value;
   __s64 status = v == 0 ? (n.status ? -14 : 0) : v == 1 ? 0 :
                  v == 2 ? value == 0 : v == 3 ? value == PX3_SOURCE_INITIAL :
                  value == PX3_OUTPUT_INITIAL;
   __u64 destination = status ? PX3_OUTPUT_INITIAL : value;
   __u64 writes = status ? 0 : PX3_CALLS;
   __u64 disagree = destination == n.destination ? 0 : PX3_CALLS;
   unexpected += c.calls != PX3_CALLS || c.value != value || c.status != status ||
                 c.destination != destination || c.writes != writes || c.disagree != disagree;
   total_calls += c.calls; source_disagree += c.disagree;
   if (c.writes < n.writes) missed_stores += n.writes - c.writes;
   if (c.writes > n.writes) extra_stores += c.writes - n.writes;
   printf("PX3_STORE_COMPILED name=%s index=%u calls=%llu writes=%llu destination=%llx value=%llx status=%lld disagree=%llu\n",
          names[v], i, c.calls, c.writes, c.destination, c.value, c.status, c.disagree);
  }
 }
 printf("PX3_STORE_DONE calls=%u source_disagree=%u missed_stores=%u extra_stores=%u unexpected=%u\n",
        total_calls, source_disagree, missed_stores, extra_stores, unexpected);
 close(fd);
 for (unsigned i = 0; i < 5; i++) {
  bpf_link__destroy(links[i]); bpf_object__close(objects[i]);
 }
 return unexpected ? 2 : 0;
}
