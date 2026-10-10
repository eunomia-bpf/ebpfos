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
 static char log[8 << 20];
 unsigned failures = 0, calls = 0, timer_calls = 0, faults = 0;
 unsigned partial_calls = 0, prefix_bytes = 0, partial_fault_bytes = 0;
 unsigned compiled_calls = 0, helper_task_faults = 0, helper_interrupt_denied = 0;
 bpf_object_open_opts opts = {};
 opts.sz = sizeof(opts); opts.kernel_log_buf = log;
 opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 auto *reject = bpf_object__open_file("/typed-store.o", &opts);
 if (libbpf_get_error(reject)) return 2;
 int err = bpf_object__load(reject);
 std::ofstream("/typed-store.log") << log;
 printf("PX3_STOREPREFIX_REJECT error=%d\n", err);
 if (err != -13 || !std::strstr(log, "only read is supported")) return 2;
 bpf_object__close(reject);
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 int fd = open("/dev/px3-store-prefix", O_RDWR);
 if (fd < 0) return 2;
 for (unsigned variant = 0; variant < 6; variant++) {
  unsigned length = px3_length(variant);
  log[0] = 0;
  std::string path = "/write-" + std::to_string(length);
  auto *object = bpf_object__open_file((path + ".o").c_str(), &opts);
  if (libbpf_get_error(object)) return 2;
  err = bpf_object__load(object);
  std::ofstream(path + ".log") << log;
  printf("PX3_STOREPREFIX_ADMIT variant=%u length=%u error=%d\n", variant, length, err);
  if (err) return 2;
  auto *program = bpf_object__next_program(object, nullptr);
  auto *link = bpf_program__attach_raw_tracepoint(program, "px3_store_prefix_tp");
  if (libbpf_get_error(link)) return 2;
  bpf_prog_info info = {};
  __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  if (!save_machine(bpf_program__fd(program), path, info)) return 2;
  printf("PX3_STOREPREFIX_PROGRAM variant=%u length=%u insns=%u jit_bytes=%u\n",
         variant, length, info.xlated_prog_len / 8, info.jited_prog_len);
  px3_request native = {}; native.variant = variant;
  if (ioctl(fd, PX3_RUN, &native)) return 2;
  failures += native.cpu != 0 || native.timeout || !native.mapped ||
              !native.guard_unmapped || native.entry_depth || native.exit_depth;
  printf("PX3_STOREPREFIX_MAPPING variant=%u length=%u mapped=%u guard_unmapped=%u cpu=%u timeout=%u entry_depth=%d exit_depth=%d\n",
         variant, length, native.mapped, native.guard_unmapped, native.cpu, native.timeout,
         native.entry_depth, native.exit_depth);
  auto *map = bpf_object__find_map_by_name(object, ".bss");
  if (!map || bpf_map__value_size(map) != sizeof(px3_compiled)) return 2;
  unsigned key = 0;
  px3_compiled compiled = {};
  if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &compiled)) return 2;
  info = {}; size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  failures += info.recursion_misses != 0;
  printf("PX3_STOREPREFIX_RECURSION variant=%u length=%u misses=%llu\n", variant, length, info.recursion_misses);
  for (unsigned kind = 0; kind < 2; kind++) {
   for (unsigned phase = 0; phase < PX3_PHASES; phase++) {
    for (unsigned writable = 0; writable < PX3_CASES; writable++) {
     const auto &n = native.cell[kind][phase][writable];
     const auto &c = compiled.cell[kind][phase][writable];
     int depth = phase * 2;
     long status = writable < length ? -14 : 0;
     unsigned prefix = px3_prefix(variant, writable), start = PX3_BUFFER - writable;
     unsigned extra = 0;
     failures += n.calls != PX3_CALLS || n.errors || n.status != status ||
         n.faults != (status ? n.calls : 0) || n.load_context_changed || n.entry_context_changed ||
         n.hard != (kind ? n.calls : 0) || n.irq_disabled != (kind ? n.calls : 0) ||
         n.before != depth || n.after != depth;
     failures += c.calls != PX3_CALLS || c.errors || c.depth_error || c.rcu_error ||
         c.status != (kind ? -1 : -14) || c.before != depth || c.after != depth;
     for (unsigned i = 0; i < PX3_BUFFER; i++) {
      if (i >= start && i < start + prefix) failures += n.data[i] != 0x40 + i - start;
      else if (status && i >= start && i < start + length) extra += n.data[i] != PX3_FILL;
      else failures += n.data[i] != PX3_FILL;
      failures += n.compiled_data[i] != PX3_FILL;
     }
     if (status && prefix) { partial_calls += n.calls; prefix_bytes += prefix * n.calls; }
     partial_fault_bytes += extra * n.calls;
     calls += n.calls; compiled_calls += c.calls; faults += n.faults;
     if (kind) { timer_calls += n.calls; helper_interrupt_denied += c.calls; }
     else helper_task_faults += c.calls;
     printf("PX3_STOREPREFIX_NATIVE variant=%u length=%u kind=%u phase=%u writable=%u prefix=%u calls=%llu faults=%llu status=%lld errors=%llu load_context_changed=%llu entry_context_changed=%llu hard=%llu irq_disabled=%llu before=%d after=%d extra=%u data=%s compiled_data=%s\n",
            variant, length, kind, phase, writable, prefix, n.calls, n.faults, n.status, n.errors,
            n.load_context_changed, n.entry_context_changed, n.hard, n.irq_disabled,
            n.before, n.after, extra, hex_data(n.data).c_str(), hex_data(n.compiled_data).c_str());
     printf("PX3_STOREPREFIX_COMPILED variant=%u length=%u kind=%u phase=%u writable=%u calls=%llu status=%lld errors=%llu depth_error=%llu rcu_error=%llu before=%d after=%d\n",
            variant, length, kind, phase, writable, c.calls, c.status, c.errors,
            c.depth_error, c.rcu_error, c.before, c.after);
    }
   }
  }
  bpf_link__destroy(link); bpf_object__close(object);
 }
 printf("PX3_STOREPREFIX_DONE native_calls=%u compiled_calls=%u timer_calls=%u native_faults=%u partial_calls=%u prefix_bytes=%u partial_fault_bytes=%u helper_task_faults=%u helper_interrupt_denied=%u failures=%u\n",
        calls, compiled_calls, timer_calls, faults, partial_calls, prefix_bytes,
        partial_fault_bytes, helper_task_faults, helper_interrupt_denied, failures);
 close(fd); return failures ? 2 : 0;
}
