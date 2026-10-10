// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"

static const char *names[] = {"typed", "helper"};
static bpf_object *objects[2];
static bpf_link *links[2];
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
 for (unsigned i = 0; i < 2; i++) {
  log[0] = 0;
  bpf_object_open_opts opts = {};
  opts.sz = sizeof(opts); opts.kernel_log_buf = log;
  opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
  std::string path = std::string("/") + names[i];
  auto *object = bpf_object__open_file((path + ".o").c_str(), &opts);
  if (libbpf_get_error(object)) return 2;
  int err = bpf_object__load(object);
  std::ofstream(path + ".log") << log;
  printf("PX3_PFSCOPE_ADMIT name=%s error=%d\n", names[i], err);
  if (err) return 2;
  objects[i] = object;
  auto *program = bpf_object__next_program(object, nullptr);
  links[i] = bpf_program__attach_raw_tracepoint(program, "px3_pf_scope_tp");
  if (libbpf_get_error(links[i])) return 2;
  bpf_prog_info info = {};
  __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  if (!save_machine(bpf_program__fd(program), path, info)) return 2;
  printf("PX3_PFSCOPE_PROGRAM name=%s insns=%u jit_bytes=%u\n", names[i],
         info.xlated_prog_len / 8, info.jited_prog_len);
 }
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 int fd = open("/dev/px3-pf-scope", O_RDWR);
 px3_request native = {};
 if (fd < 0 || ioctl(fd, PX3_RUN, &native)) return 2;
 unsigned failures = native.cpu != 0 || native.timeout || !native.mapped || !native.guard_unmapped || native.entry_depth || native.exit_depth;
 printf("PX3_PFSCOPE_MAPPING mapped=%u guard_unmapped=%u cpu=%u timeout=%u entry_depth=%d exit_depth=%d\n",
        native.mapped, native.guard_unmapped, native.cpu, native.timeout, native.entry_depth, native.exit_depth);
 unsigned timer_calls = 0, native_faults = 0;
 for (unsigned kind = 0; kind < 2; kind++) {
  for (unsigned phase = 0; phase < PX3_PHASES; phase++) {
   for (unsigned index = 0; index < PX3_CASES; index++) {
    const auto &n = native.cell[kind][phase][index];
    int depth = phase;
    __u64 value = index >= 2 ? PX3_INITIAL : index == 0 ? 0xa5a5a5a5a5a5a5a5ULL : 0;
    failures += n.calls != PX3_CALLS || n.faults != (index >= 2 ? PX3_CALLS : 0) ||
        (!n.faults && n.value != value) || n.status != (index >= 2 ? -14 : 0) || n.wrong_value || n.load_context_changed || n.entry_context_changed ||
        n.hard != (kind ? n.calls : 0) || n.irq_disabled != (kind ? n.calls : 0) ||
        n.watching != n.calls || n.atomic != (kind ? n.calls : 0) ||
        n.handler_disabled != (kind || phase ? n.calls : 0) || n.depth_min != depth || n.depth_max != depth;
    if (kind) timer_calls += n.calls;
    native_faults += n.faults;
    printf("PX3_PFSCOPE_NATIVE kind=%u phase=%u index=%u calls=%llu faults=%llu value=%llx status=%lld "
           "wrong_value=%llu load_context_changed=%llu entry_context_changed=%llu hard=%llu "
           "irq_disabled=%llu watching=%llu atomic=%llu handler_disabled=%llu depth_min=%d depth_max=%d\n", kind, phase, index,
           n.calls, n.faults, n.value, n.status, n.wrong_value, n.load_context_changed,
           n.entry_context_changed, n.hard, n.irq_disabled, n.watching, n.atomic, n.handler_disabled, n.depth_min, n.depth_max);
   }
  }
 }
 unsigned calls = 0, compiled_faults = 0;
 for (unsigned v = 0; v < 2; v++) {
  auto *map = bpf_object__find_map_by_name(objects[v], ".bss");
  if (!map || bpf_map__value_size(map) != sizeof(px3_compiled)) return 2;
  unsigned key = 0;
  px3_compiled compiled = {};
  if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &compiled)) return 2;
  auto *program = bpf_object__next_program(objects[v], nullptr);
  bpf_prog_info info = {};
  __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  failures += info.recursion_misses != 0;
  printf("PX3_PFSCOPE_RECURSION name=%s misses=%llu\n", names[v], info.recursion_misses);
  for (unsigned kind = 0; kind < 2; kind++) {
   for (unsigned phase = 0; phase < PX3_PHASES; phase++) {
    for (unsigned index = 0; index < PX3_CASES; index++) {
     const auto &c = compiled.cell[kind][phase][index];
     int depth = phase;
     failures += c.calls != PX3_CALLS || c.errors || c.depth_error || c.rcu_error ||
         c.value != (index == 0 ? 0xa5a5a5a5a5a5a5a5ULL : 0) ||
         c.status != (v && index >= 2 ? -14 : 0) ||
         c.before_min != depth || c.before_max != depth || c.after_min != depth || c.after_max != depth;
     calls += c.calls;
     if (index >= 2) compiled_faults += c.calls;
     printf("PX3_PFSCOPE_COMPILED name=%s kind=%u phase=%u index=%u calls=%llu value=%llx "
            "status=%lld errors=%llu depth_error=%llu rcu_error=%llu before_min=%d before_max=%d after_min=%d after_max=%d\n",
            names[v], kind, phase, index, c.calls, c.value, c.status, c.errors, c.depth_error, c.rcu_error,
            c.before_min, c.before_max, c.after_min, c.after_max);
    }
   }
  }
 }
 printf("PX3_PFSCOPE_DONE calls=%u timer_calls=%u native_faults=%u compiled_faults=%u failures=%u\n",
        calls, timer_calls, native_faults, compiled_faults, failures);
 close(fd);
 for (unsigned i = 0; i < 2; i++) { bpf_link__destroy(links[i]); bpf_object__close(objects[i]); }
 return failures ? 2 : 0;
}
