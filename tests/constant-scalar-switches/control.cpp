// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <cstdint>
#include <cerrno>
#ifdef NATIVE
extern "C" int scalar_mux_control(void *);
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#endif
struct Input { uint64_t index, result; };
int main(int argc, char **argv) {
#ifndef NATIVE
  if (argc < 2) return 2;
  std::vector<char> log(8 << 20);
  LIBBPF_OPTS(bpf_object_open_opts, open,
      .kernel_log_buf = log.data(), .kernel_log_size = log.size(), .kernel_log_level = 2);
  auto *object = bpf_object__open_file(argv[1], &open);
  if (libbpf_get_error(object)) return 3;
  int rc = bpf_object__load(object);
  std::ofstream(std::string(argv[1]) + ".verifier.log") << log.data();
  printf("MUX_LOAD rc=%d\n", rc);
  if (rc) return 4;
  if (argc == 3) { bpf_object__close(object); return 0; }
  auto *program = bpf_object__find_program_by_name(object, "scalar_mux_control");
  if (!program) return 5;
#endif
  for (unsigned n = 0; n != 128; ++n) {
    uint64_t index = n < 64 ? n : n < 96 ? UINT64_MAX - (n-64) :
        (uint64_t(1) << 63) + (n-96);
    Input in = {index, 0}, out = {};
#ifdef NATIVE
    if (scalar_mux_control(&in)) return 6;
    out = in;
#else
    // Syscall test-run copies its context back to ctx_in; ctx_out is refused.
    LIBBPF_OPTS(bpf_test_run_opts, run, .ctx_in = &in, .ctx_size_in = sizeof(in));
    int rc = bpf_prog_test_run_opts(bpf_program__fd(program), &run);
    if (rc || run.retval) {
      printf("MUX_RUN_ERROR input=%u rc=%d errno=%d retval=%u\n", n, rc, errno, run.retval);
      return 6;
    }
    out = in;
#endif
    if (out.index != index) return 7;
    printf("MUX input=%016llx result=%016llx\n",
        (unsigned long long)index, (unsigned long long)out.result);
  }
#ifndef NATIVE
  bpf_object__close(object);
#endif
  return 0;
}
