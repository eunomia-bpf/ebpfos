// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cerrno>
#include <fstream>
#include <string>
#include "abi.h"

static const char *names[] = {"bare", "irq_pair", "rcu_pair",
                            "irq_forged", "irq_leak", "rcu_unlock", "rcu_leak"};
static bpf_object *objects[PX3_VARIANTS];
int main()
{
 static char log[1 << 20];
 px3_bind bind = {};
 for (unsigned i = 0; i < sizeof(names) / sizeof(names[0]); ++i) {
  log[0] = 0;
  bpf_object_open_opts opts = {};
  opts.sz = sizeof(opts); opts.kernel_log_buf = log;
  opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
  std::string path = std::string("/") + names[i];
  auto *obj = bpf_object__open_file((path + ".o").c_str(), &opts);
  if (libbpf_get_error(obj)) return 2;
  int err = bpf_object__load(obj);
  std::ofstream(path + ".log") << log;
  bool expected = i < PX3_VARIANTS;
  printf("PX3_INHERITED_ADMIT name=%s admitted=%d error=%d expected=%d\n",
         names[i], err == 0, err, expected);
  if ((err == 0) != expected) return 2;
  if (!expected) { bpf_object__close(obj); continue; }
  auto *program = bpf_object__next_program(obj, nullptr);
  bind.fd[i] = bpf_program__fd(program);
  objects[i] = obj;
  bpf_prog_info info = {};
  __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bind.fd[i], &info, &size)) return 2;
  printf("PX3_INHERITED_PROGRAM name=%s insns=%u jit_bytes=%u\n",
         names[i], info.xlated_prog_len / 8, info.jited_prog_len);
 }
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 int fd = open("/dev/px3-inherited", O_RDWR);
 if (fd < 0 || ioctl(fd, PX3_BIND, &bind)) return 2;
 px3_results results = {};
 bool complete = false;
 for (unsigned i = 0; i < 5000; ++i) {
  if (!ioctl(fd, PX3_RESULTS, &results)) { complete = true; break; }
  if (errno != EAGAIN) return 2;
  usleep(1000);
 }
 if (!complete) return 2;
 unsigned failures = 0;
 for (unsigned context = 0; context < 2; ++context) {
  for (unsigned v = 0; v < PX3_VARIANTS; ++v) {
   const auto &m = context ? results.timer[v] : results.task[v];
   auto expected = context ? PX3_TIMER_TICKS * PX3_TICK_CALLS : PX3_TASK_CALLS;
   failures += m.calls != static_cast<unsigned>(expected) || m.wrong_value ||
               m.changed_irq || m.changed_rcu || m.changed_preempt ||
               m.watching != m.calls || m.hard != (context ? m.calls : 0) ||
               m.irq_disabled != (context ? m.calls : 0);
   printf("PX3_INHERITED_RESULT context=%s name=%s calls=%llu wrong_value=%llu "
          "changed_irq=%llu changed_rcu=%llu changed_preempt=%llu hard=%llu "
          "irq_disabled=%llu watching=%llu rcu_min=%d rcu_max=%d "
          "mean_ns=%.3f max_ns=%llu\n", context ? "hardirq" : "task", names[v],
          m.calls, m.wrong_value, m.changed_irq, m.changed_rcu, m.changed_preempt,
          m.hard, m.irq_disabled, m.watching, m.rcu_min, m.rcu_max,
          static_cast<double>(m.total_ns) / m.calls, m.max_ns);
  }
 }
 printf("PX3_INHERITED_DONE calls=%u failures=%u\n",
        PX3_VARIANTS * (PX3_TASK_CALLS + PX3_TIMER_TICKS * PX3_TICK_CALLS), failures);
 close(fd);
 for (auto *obj : objects) bpf_object__close(obj);
 return failures ? 2 : 0;
}
