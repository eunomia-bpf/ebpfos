// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <fstream>
#include <cstring>
#include <vector>
#include <algorithm>
#include "abi.h"
int main(int argc, char **argv)
{
 if (argc != 2 || (strcmp(argv[1], "native") && strcmp(argv[1], "bpf"))) return 2;
 static_assert(sizeof(px3_memory) == 384);
 static char log[1 << 20];
 bpf_object_open_opts opts = {};
 opts.sz = sizeof(opts); opts.kernel_log_buf = log;
 opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 auto *obj = bpf_object__open_file("/component.o", &opts);
 if (libbpf_get_error(obj)) return 2;
 int err = bpf_object__load(obj);
 std::ofstream("/verifier.log") << log;
 if (err) return 2;
 px3_request request = {};
 request.program_fd = bpf_program__fd(bpf_object__next_program(obj, nullptr));
 request.compiled = !strcmp(argv[1], "bpf");
 auto *map = bpf_object__find_map_by_name(obj, ".data");
 if (!map || bpf_map__value_size(map) != sizeof(px3_memory)) {
  fputs("cannot find the fixture's .data section map\n", stderr); return 2;
 }
 printf("PX3_SCRATCH_MAP section=.data name=%s bytes=%u\n", bpf_map__name(map), bpf_map__value_size(map));
 request.map_fd = bpf_map__fd(map);
 bpf_prog_info info = {};
 __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(request.program_fd, &info, &size) || !info.jited_prog_len) return 2;
 printf("PX3_SCRATCH_PROGRAM mode=%s insns=%u jit_bytes=%u\n",
        argv[1], info.xlated_prog_len / 8, info.jited_prog_len);
 std::vector<unsigned char> bytes(info.jited_prog_len);
 info = {}; info.jited_prog_len = bytes.size(); info.jited_prog_insns = (__u64)bytes.data();
 if (bpf_prog_get_info_by_fd(request.program_fd, &info, &size)) return 2;
 std::ofstream jit("/jit.log");
 const char hex[] = "0123456789abcdef";
 for (auto byte : bytes) jit << hex[byte >> 4] << hex[byte & 15];
 jit << '\n'; jit.close();
 fflush(stdout);
 int fd = open("/dev/px3-scratch", O_RDWR);
 if (fd < 0 || ioctl(fd, PX3_RUN, &request)) { perror("scratch"); return 2; }
 unsigned failures = request.values_changed != 0;
 printf("PX3_SCRATCH_LAYOUT mode=%s base_mod64=%u bytes=%zu values_changed=%llu\n",
        argv[1], request.base_mod64, sizeof(px3_memory), request.values_changed);
 const char *names[] = {"shared", "packed", "separated"};
 unsigned long long total_calls = 0;
 for (const auto &sample : request.samples) {
  if ((sample.active != 1 && sample.active != 4) || sample.variant >= PX3_VARIANTS) return 2;
  unsigned long long first = ~0ULL, last = 0, latest_start = 0, earliest_end = ~0ULL;
  for (unsigned i = 0; i < sample.active; ++i) {
   const auto &r = sample.worker[i];
   failures += r.calls != PX3_CALLS || r.errors || r.cpu_before != i || r.cpu_after != i;
   total_calls += r.calls;
   first = std::min(first, r.start_ns); last = std::max(last, r.end_ns);
   latest_start = std::max(latest_start, r.start_ns); earliest_end = std::min(earliest_end, r.end_ns);
   printf("PX3_SCRATCH_WORKER mode=%s active=%u round=%u variant=%s cpu=%u "
          "start_ns=%llu end_ns=%llu calls=%llu errors=%llu\n", argv[1], sample.active,
          sample.round, names[sample.variant], i, r.start_ns, r.end_ns, r.calls, r.errors);
  }
  auto overlap = earliest_end > latest_start ? earliest_end - latest_start : 0;
  printf("PX3_SCRATCH_SAMPLE mode=%s active=%u round=%u variant=%s span_ns=%llu overlap_ns=%llu ns_per_worker_call=%.3f\n",
         argv[1], sample.active, sample.round, names[sample.variant], last - first, overlap,
         static_cast<double>(last - first) / PX3_CALLS);
 }
 printf("PX3_SCRATCH_DONE mode=%s samples=%u calls=%llu failures=%u\n",
        argv[1], PX3_SAMPLES, total_calls, failures);
 close(fd); bpf_object__close(obj);
 return failures ? 2 : 0;
}
