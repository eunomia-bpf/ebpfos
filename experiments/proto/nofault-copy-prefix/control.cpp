// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"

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
static std::string hex_data(const __u8 *data)
{
 const char *hex = "0123456789abcdef";
 std::string result;
 for (unsigned i = 0; i < PX3_BUFFER; i++) {
  result += hex[data[i] >> 4]; result += hex[data[i] & 15];
 }
 return result;
}
int main()
{
 const unsigned lengths[] = {8, 15, 24};
 static char log[8 << 20];
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 int fd = open("/dev/px3-copy-prefix", O_RDWR);
 if (fd < 0) return 2;
 unsigned failures = 0, native_calls = 0, compiled_calls = 0, timer_calls = 0;
 unsigned native_faults = 0, compiled_faults = 0, differences = 0;
 unsigned prefix_calls = 0, prefix_bytes = 0;
 for (unsigned length : lengths) {
  log[0] = 0;
  std::string path = "/copy-" + std::to_string(length);
  bpf_object_open_opts opts = {};
  opts.sz = sizeof(opts); opts.kernel_log_buf = log;
  opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
  auto *object = bpf_object__open_file((path + ".o").c_str(), &opts);
  if (libbpf_get_error(object)) return 2;
  int err = bpf_object__load(object);
  std::ofstream(path + ".log") << log;
  printf("PX3_COPYPREFIX_ADMIT length=%u error=%d\n", length, err);
  if (err) return 2;
  auto *program = bpf_object__next_program(object, nullptr);
  auto *link = bpf_program__attach_raw_tracepoint(program, "px3_copy_prefix_tp");
  if (libbpf_get_error(link)) return 2;
  bpf_prog_info info = {};
  __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  if (!save_machine(bpf_program__fd(program), path, info)) return 2;
  printf("PX3_COPYPREFIX_PROGRAM length=%u insns=%u jit_bytes=%u\n",
         length, info.xlated_prog_len / 8, info.jited_prog_len);
  px3_request native = {}; native.length = length;
  if (ioctl(fd, PX3_RUN, &native)) return 2;
  failures += native.cpu != 0 || native.timeout || !native.mapped ||
              !native.guard_unmapped || native.entry_depth || native.exit_depth;
  printf("PX3_COPYPREFIX_MAPPING length=%u mapped=%u guard_unmapped=%u cpu=%u timeout=%u entry_depth=%d exit_depth=%d\n",
         length, native.mapped, native.guard_unmapped, native.cpu, native.timeout,
         native.entry_depth, native.exit_depth);
  auto *map = bpf_object__find_map_by_name(object, ".bss");
  if (!map || bpf_map__value_size(map) != sizeof(px3_compiled)) return 2;
  unsigned key = 0;
  px3_compiled compiled = {};
  if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &compiled)) return 2;
  info = {}; size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  failures += info.recursion_misses != 0;
  printf("PX3_COPYPREFIX_RECURSION length=%u misses=%llu\n", length, info.recursion_misses);
  for (unsigned kind = 0; kind < 2; kind++) {
   for (unsigned phase = 0; phase < PX3_PHASES; phase++) {
    for (unsigned readable = 0; readable < PX3_CASES; readable++) {
     const auto &n = native.cell[kind][phase][readable];
     const auto &c = compiled.cell[kind][phase][readable];
     int depth = phase * 2;
     long status = readable < length ? -14 : 0;
     unsigned prefix = px3_prefix(length, readable);
     failures += n.calls != PX3_CALLS || n.errors || n.status != status ||
         n.faults != (status ? n.calls : 0) || n.load_context_changed || n.entry_context_changed ||
         n.hard != (kind ? n.calls : 0) || n.irq_disabled != (kind ? n.calls : 0) ||
         n.before != depth || n.after != depth;
     failures += c.calls != PX3_CALLS || c.errors || c.depth_error || c.rcu_error ||
         c.status != status || c.faults != (status ? c.calls : 0) || c.before != depth || c.after != depth;
     for (unsigned i = 0; i < PX3_BUFFER; i++) {
      if (i < prefix) failures += n.data[i] != 0x80 - readable + i;
      if (i >= length) failures += n.data[i] != PX3_FILL;
      __u8 expected = i >= length ? PX3_FILL : status ? 0 : 0x80 - readable + i;
      failures += c.data[i] != expected;
     }
     bool differs = std::memcmp(n.data, c.data, PX3_BUFFER) != 0;
     if (!status) failures += differs;
     if (status && prefix) { prefix_calls += c.calls; prefix_bytes += prefix * c.calls; }
     differences += differs ? c.calls : 0;
     native_calls += n.calls; compiled_calls += c.calls;
     if (kind) timer_calls += n.calls;
     native_faults += n.faults; compiled_faults += c.faults;
     printf("PX3_COPYPREFIX_NATIVE length=%u kind=%u phase=%u readable=%u prefix=%u calls=%llu faults=%llu status=%lld errors=%llu load_context_changed=%llu entry_context_changed=%llu hard=%llu irq_disabled=%llu before=%d after=%d data=%s\n",
            length, kind, phase, readable, prefix, n.calls, n.faults, n.status, n.errors,
            n.load_context_changed, n.entry_context_changed, n.hard, n.irq_disabled,
            n.before, n.after, hex_data(n.data).c_str());
     printf("PX3_COPYPREFIX_COMPILED length=%u kind=%u phase=%u readable=%u prefix=%u calls=%llu faults=%llu status=%lld errors=%llu depth_error=%llu rcu_error=%llu before=%d after=%d differs=%u data=%s\n",
            length, kind, phase, readable, prefix, c.calls, c.faults, c.status, c.errors,
            c.depth_error, c.rcu_error, c.before, c.after, differs, hex_data(c.data).c_str());
    }
   }
  }
  bpf_link__destroy(link); bpf_object__close(object);
 }
 printf("PX3_COPYPREFIX_DONE native_calls=%u compiled_calls=%u timer_calls=%u native_faults=%u compiled_faults=%u differences=%u prefix_calls=%u prefix_bytes=%u failures=%u\n",
        native_calls, compiled_calls, timer_calls, native_faults, compiled_faults,
        differences, prefix_calls, prefix_bytes, failures);
 close(fd); return failures ? 2 : 0;
}
