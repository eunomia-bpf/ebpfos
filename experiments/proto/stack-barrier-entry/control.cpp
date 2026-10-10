// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <fstream>
#include <cstring>
#include <vector>
#include <string>
#include "abi.h"
int main(int argc, char **argv)
{
 if (argc != 2 || (strcmp(argv[1], "native") && strcmp(argv[1], "bpf"))) return 2;
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) { perror("affinity"); return 2; }
 px3_request request = {};
 request.compiled = !strcmp(argv[1], "bpf");
 bpf_object *objects[4] = {};
 for (unsigned i = 0; i < 4; i++) {
  static char log[1 << 20]; memset(log, 0, sizeof(log));
  bpf_object_open_opts opts = {};
  opts.sz = sizeof(opts); opts.kernel_log_buf = log;
  opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
  auto path = "/v" + std::to_string(i) + ".o";
  objects[i] = bpf_object__open_file(path.c_str(), &opts);
  if (libbpf_get_error(objects[i])) return 2;
  int err = bpf_object__load(objects[i]);
  std::ofstream("/verifier" + std::to_string(i) + ".log") << log;
  printf("PX3_STACK_LOAD variant=%u result=%d\n", i, err); fflush(stdout);
  if (err) return 2;
  request.fd[i] = bpf_program__fd(bpf_object__next_program(objects[i], nullptr));
  bpf_prog_info info = {}; __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(request.fd[i], &info, &size) || !info.jited_prog_len) return 2;
  printf("PX3_STACK_PROGRAM variant=%u insns=%u jit_bytes=%u\n", i, info.xlated_prog_len / 8, info.jited_prog_len);
  std::vector<unsigned char> bytes(info.jited_prog_len);
  info = {}; info.jited_prog_len = bytes.size(); info.jited_prog_insns = (__u64)bytes.data();
  if (bpf_prog_get_info_by_fd(request.fd[i], &info, &size)) return 2;
  std::ofstream jit("/jit" + std::to_string(i) + ".log"); const char hex[] = "0123456789abcdef";
  for (auto byte : bytes) jit << hex[byte >> 4] << hex[byte & 15];
  jit << '\n';
 }
 for (unsigned atomic = 0; atomic < 2; atomic++) {
  static char log[1 << 20]; memset(log, 0, sizeof(log));
  bpf_object_open_opts opts = {};
  opts.sz = sizeof(opts); opts.kernel_log_buf = log;
  opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
  auto path = "/range" + std::to_string(atomic) + ".o";
  auto *obj = bpf_object__open_file(path.c_str(), &opts);
  if (libbpf_get_error(obj)) return 2;
  int err = bpf_object__load(obj);
  std::ofstream("/range" + std::to_string(atomic) + ".log") << log;
  printf("PX3_STACK_RANGE atomic=%u result=%d\n", atomic, err);
  bpf_object__close(obj);
  if ((!atomic && err) || (atomic && !err)) return 2;
 }
 fflush(stdout);
 int fd = open("/dev/px3-stack", O_RDWR);
 if (fd < 0 || ioctl(fd, PX3_RUN, &request)) { perror("stack"); return 2; }
 unsigned failures = 0;
 for (const auto &s : request.samples) {
  failures += s.errors != 0;
  printf("PX3_STACK_SAMPLE mode=%s variant=%u round=%u elapsed_ns=%llu errors=%llu ns_per_call=%.3f\n",
         argv[1], s.variant, s.round, s.elapsed_ns, s.errors, double(s.elapsed_ns) / PX3_CALLS);
 }
 for (unsigned v = 0; v < 2; v++) {
  const auto &n = request.nested[v];
  failures += n.task_calls != PX3_CALLS || n.timer_calls == 0 || n.timer_errors || n.not_hard ||
              n.irq_enabled || n.changed_state || n.text_hits == 0 || (v == 0 ? n.task_errors != 0 : n.task_errors == 0);
  printf("PX3_STACK_NESTED mode=%s variant=%u cpu=%u task_calls=%llu task_errors=%llu timer_calls=%llu timer_errors=%llu "
         "not_hard=%llu irq_enabled=%llu changed_state=%llu missing_regs=%llu text_hits=%llu text_bytes=%u\n",
         argv[1], v + 2, n.cpu, n.task_calls, n.task_errors, n.timer_calls, n.timer_errors,
         n.not_hard, n.irq_enabled, n.changed_state, n.missing_regs, n.text_hits, n.text_bytes);
  for (unsigned offset = 0; offset < PX3_HIST; offset++)
   if (n.offsets[offset]) printf("PX3_STACK_IP mode=%s variant=%u offset=%u hits=%llu\n", argv[1], v + 2, offset, n.offsets[offset]);
 }
 printf("PX3_STACK_DONE mode=%s failures=%u\n", argv[1], failures);
 close(fd);
 for (auto *obj : objects) bpf_object__close(obj);
 return failures ? 2 : 0;
}
