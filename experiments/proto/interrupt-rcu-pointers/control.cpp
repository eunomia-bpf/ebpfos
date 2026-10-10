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

static const char *names[] = {"implicit", "local", "borrowed_read", "reload", "stale"};
static bpf_object *objects[PX3_VARIANTS];
static bpf_link *links[PX3_VARIANTS];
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
  printf("PX3_RCU_ADMIT name=%s error=%d expected=%u\n", names[i], err, i < 4);
  if ((err == 0) != (i < 4)) return 2;
  if (i == 4) { bpf_object__close(object); continue; }
  objects[i] = object;
  auto *program = bpf_object__next_program(object, nullptr);
  links[i] = bpf_program__attach_raw_tracepoint(program, "px3_rcu_entry_tp");
  if (libbpf_get_error(links[i])) return 2;
  bpf_prog_info info = {};
  __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  if (!save_machine(bpf_program__fd(program), path, info)) return 2;
  printf("PX3_RCU_PROGRAM name=%s insns=%u jit_bytes=%u\n", names[i],
         info.xlated_prog_len / 8, info.jited_prog_len);
 }
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 int fd = open("/dev/px3-rcu-pointer", O_RDWR);
 px3_request native = {};
 if (fd < 0 || ioctl(fd, PX3_RUN, &native)) return 2;
 unsigned failures = native.cpu != 0 || native.timeout;
 for (unsigned kind = 0; kind < 2; kind++) {
  for (unsigned phase = 0; phase < PX3_PHASES; phase++) {
   const auto &m = native.cell[kind][phase];
   int depth = phase + !kind;
   failures += m.calls != PX3_CALLS || m.changed_irq || m.changed_rcu ||
       m.changed_preempt || m.hard != (kind ? m.calls : 0) ||
       m.irq_disabled != (kind ? m.calls : 0) || m.watching != m.calls ||
       m.depth_min != depth || m.depth_max != depth;
   printf("PX3_RCU_NATIVE kind=%u phase=%u calls=%llu depth_min=%d depth_max=%d "
          "hard=%llu irq_disabled=%llu watching=%llu changed_irq=%llu "
          "changed_rcu=%llu changed_preempt=%llu\n", kind, phase, m.calls,
          m.depth_min, m.depth_max, m.hard, m.irq_disabled, m.watching,
          m.changed_irq, m.changed_rcu, m.changed_preempt);
  }
 }
 for (unsigned v = 0; v < PX3_VARIANTS; v++) {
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
  printf("PX3_RCU_RECURSION name=%s misses=%llu\n", names[v], info.recursion_misses);
  for (unsigned kind = 0; kind < 2; kind++) {
   for (unsigned phase = 0; phase < PX3_PHASES; phase++) {
    const auto &c = compiled.cell[kind][phase];
    int depth = phase + !kind + 1, inside = depth + (v != 0);
    failures += c.calls != PX3_CALLS || c.wrong_value || c.storage_error || c.depth_error ||
        c.before_min != depth || c.before_max != depth ||
        c.inside_min != inside || c.inside_max != inside ||
        c.after_min != depth || c.after_max != depth;
    printf("PX3_RCU_COMPILED name=%s kind=%u phase=%u calls=%llu wrong_value=%llu storage_error=%llu depth_error=%llu "
           "before_min=%d before_max=%d inside_min=%d inside_max=%d "
           "after_min=%d after_max=%d\n", names[v], kind, phase, c.calls,
           c.wrong_value, c.storage_error, c.depth_error,
           c.before_min, c.before_max, c.inside_min, c.inside_max,
           c.after_min, c.after_max);
   }
  }
 }
 printf("PX3_RCU_DONE calls=%u failures=%u timeout=%u\n",
        2 * PX3_PHASES * PX3_CALLS * PX3_VARIANTS, failures, native.timeout);
 close(fd);
 for (unsigned i = 0; i < PX3_VARIANTS; i++) {
  bpf_link__destroy(links[i]); bpf_object__close(objects[i]);
 }
 return failures ? 2 : 0;
}
