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
static unsigned long long misses(int fd)
{
 bpf_prog_info info = {}; __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(fd, &info, &size)) { perror("program info"); exit(2); }
 return info.recursion_misses;
}
int main(int argc, char **argv)
{
 if (argc != 2 || (strcmp(argv[1], "native") && strcmp(argv[1], "bpf"))) return 2;
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 bool compiled = !strcmp(argv[1], "bpf");
 bpf_object *objects[2] = {}; int programs[2] = {}, maps[2] = {};
 if (compiled) {
  for (unsigned i = 0; i < 2; i++) {
   static char log[8 << 20]; memset(log, 0, sizeof(log));
   bpf_object_open_opts opts = {}; opts.sz = sizeof(opts);
   opts.kernel_log_buf = log; opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
   objects[i] = bpf_object__open_file("/component.o", &opts);
   if (libbpf_get_error(objects[i])) return 2;
   int err = bpf_object__load(objects[i]);
   std::ofstream("/verifier" + std::to_string(i) + ".log") << log;
   if (err) return 2;
   programs[i] = bpf_program__fd(bpf_object__next_program(objects[i], nullptr));
   auto *map = bpf_object__find_map_by_name(objects[i], ".bss");
   if (!map || bpf_map__value_size(map) != sizeof(px3_stats)) return 2;
   maps[i] = bpf_map__fd(map);
   bpf_prog_info info = {}; __u32 size = sizeof(info);
   if (bpf_prog_get_info_by_fd(programs[i], &info, &size) || !info.jited_prog_len) return 2;
   printf("PX3_PRIVATE_PROGRAM instance=%u insns=%u jit_bytes=%u\n", i, info.xlated_prog_len / 8, info.jited_prog_len);
   std::vector<unsigned char> bytes(info.jited_prog_len);
   info = {}; info.jited_prog_len = bytes.size(); info.jited_prog_insns = (__u64)bytes.data();
   if (bpf_prog_get_info_by_fd(programs[i], &info, &size)) return 2;
   std::ofstream jit("/jit" + std::to_string(i) + ".log"); const char hex[] = "0123456789abcdef";
   for (auto byte : bytes) jit << hex[byte >> 4] << hex[byte & 15];
   jit << '\n';
  }
 }
 fflush(stdout);
 int device = open("/dev/px3-private", O_RDWR);
 if (device < 0) return 2;
 unsigned failures = 0;
 for (unsigned mode = compiled ? 1 : 0; mode <= (compiled ? 3u : 0u); mode++) {
  px3_request request = {}; request.mode = mode;
  request.fd[0] = programs[0]; request.fd[1] = mode == 2 ? programs[1] : programs[0];
  unsigned long long before[2] = {};
  int links[2] = {-1, -1};
  if (compiled) {
   for (unsigned i = 0; i < 2; i++) {
    px3_stats zero = {}; __u32 key = 0;
    if (bpf_map_update_elem(maps[i], &key, &zero, 0)) return 2;
    before[i] = misses(programs[i]);
   }
   if (mode != 3) {
    links[0] = bpf_raw_tracepoint_open("px3_private_task_tp", request.fd[0]);
    links[1] = bpf_raw_tracepoint_open("px3_private_timer_tp", request.fd[1]);
    if (links[0] < 0 || links[1] < 0) { perror("tracepoint attach"); return 2; }
   }
  }
  if (ioctl(device, PX3_RUN, &request)) { perror("private run"); return 2; }
  px3_stats stats[2] = {}; unsigned long long skipped[2] = {};
  if (compiled) {
   for (unsigned i = 0; i < 2; i++) {
    __u32 key = 0;
    if (bpf_map_lookup_elem(maps[i], &key, &stats[i])) return 2;
    skipped[i] = misses(programs[i]) - before[i];
    if (links[i] >= 0) close(links[i]);
   }
  } else { stats[0] = request.native; }
  auto &task = stats[0]; auto &irq = stats[mode == 2 ? 1 : 0];
  auto lost = skipped[0] + skipped[1];
  failures += request.task_attempts != PX3_CALLS || (mode != 3 && task.calls[0] != PX3_CALLS) ||
              request.timer_attempts == 0 || request.text_hits == 0 || request.cpu != 0 ||
              request.not_hard || request.irq_enabled || request.changed_state;
  if (mode == 1)
   failures += task.errors[0] || irq.errors[1] || !lost || irq.calls[1] + lost != request.timer_attempts;
  else if (mode == 3)
   /* Wrong kind can itself be a corrupted private-stack spill. Compare with
    * the native attempt counts; do not require errors in one reported bucket.
    */
   failures += lost || (task.calls[0] == request.task_attempts && irq.calls[1] == request.timer_attempts &&
                       !task.errors[0] && !irq.errors[1]);
  else
   failures += lost || irq.calls[1] != request.timer_attempts || task.errors[0] || irq.errors[1];
  printf("PX3_PRIVATE_RESULT mode=%u cpu=%u task_attempts=%llu reported_task_calls=%llu reported_task_errors=%llu "
         "timer_attempts=%llu reported_timer_calls=%llu reported_timer_errors=%llu recursion_misses=%llu "
         "text_hits=%llu missing_regs=%llu not_hard=%llu irq_enabled=%llu changed_state=%llu text_bytes=%u elapsed_ns=%llu\n",
         mode, request.cpu, request.task_attempts, task.calls[0], task.errors[0],
         request.timer_attempts, irq.calls[1], irq.errors[1], lost, request.text_hits, request.missing_regs,
         request.not_hard, request.irq_enabled, request.changed_state, request.text_bytes, request.elapsed_ns);
  for (unsigned offset = 0; offset < PX3_HIST; offset++)
   if (request.offsets[offset]) printf("PX3_PRIVATE_IP mode=%u offset=%u hits=%llu\n", mode, offset, request.offsets[offset]);
 }
 printf("PX3_PRIVATE_DONE implementation=%s failures=%u\n", argv[1], failures);
 close(device); for (auto *obj : objects) if (obj) bpf_object__close(obj);
 return failures ? 2 : 0;
}
