// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <fstream>
#include <cstring>
#include "abi.h"
int main(int argc, char **argv)
{
 if (argc != 2 || (strcmp(argv[1], "native") && strcmp(argv[1], "bpf"))) return 2;
 bool compiled = !strcmp(argv[1], "bpf");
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
 request.compiled = compiled;
 bpf_prog_info info = {};
 __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(request.program_fd, &info, &size)) return 2;
 printf("PX3_MESSAGE_PROGRAM mode=%s insns=%u jit_bytes=%u\n",
        argv[1], info.xlated_prog_len / 8, info.jited_prog_len);
 fflush(stdout);
 int fd = open("/dev/px3-message", O_RDWR);
 if (fd < 0 || ioctl(fd, PX3_RUN, &request)) { perror("message"); return 2; }
 unsigned failures = 0;
 const char *names[] = {"relaxed", "ordered", "reversed"};
 for (unsigned mode = 0; mode < PX3_MODES; ++mode) {
  const auto &m = request.measurements[mode];
  failures += m.not_ready + m.published + m.stale != PX3_TRIALS ||
              m.noise != PX3_TRIALS * 32 ||
              (mode < 2 && (m.stale || !m.published)) || (mode == 2 && !m.stale);
  printf("PX3_MESSAGE_RESULT implementation=%s mode=%s trials=%u not_ready=%llu "
         "published=%llu stale=%llu ns=%llu noise=%llu\n",
         argv[1], names[mode], PX3_TRIALS, m.not_ready, m.published, m.stale,
         m.elapsed_ns, m.noise);
 }
 printf("PX3_MESSAGE_DONE implementation=%s trials=%u failures=%u\n",
        argv[1], PX3_TRIALS * PX3_MODES, failures);
 close(fd); bpf_object__close(obj);
 return failures ? 2 : 0;
}
