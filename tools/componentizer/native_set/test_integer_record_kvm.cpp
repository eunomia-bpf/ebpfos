// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
struct State { unsigned long first, second, actual, oracle; };
static unsigned long oracle(unsigned long x) {
  return (unsigned char)(x ^ 0x95) + (unsigned short)(x ^ 0xa593) +
      (unsigned)(x ^ 0xa5931234) + (x ^ 0xa5931234efab9876UL) +
      ((x & 7) == 3) + (unsigned short)x + (unsigned short)(x >> 32) +
      (unsigned char)x + (unsigned char)(x >> 56);
}
int main(int argc, char **argv) {
  if (argc != 3 && argc != 4) return 2;
  bool baseline = argc == 4 && !std::strcmp(argv[3], "--baseline");
  unsigned errors = 0;
  std::puts("program,load_rc,expected_admission,passed,comparisons,mismatches");
  for (const char *name : {"probe", "indirect", "scalar_address", "bool_index", "pointer_record"}) {
    std::vector<char> log(8 * 1024 * 1024);
    bpf_object_open_opts options{}; options.sz = sizeof(options);
    options.kernel_log_buf = log.data(); options.kernel_log_size = log.size(); options.kernel_log_level = 2;
    auto *object = bpf_object__open_file(argv[1], &options);
    if (libbpf_get_error(object)) return 3;
    bpf_program *program;
    bpf_object__for_each_program(program, object)
      bpf_program__set_autoload(program, !std::strcmp(bpf_program__name(program), name));
    program = bpf_object__find_program_by_name(object, name); if (!program) return 4;
    bpf_program__set_log_buf(program, log.data(), log.size()); bpf_program__set_log_level(program, 2);
    int rc = bpf_object__load(object);
    bool expected = !baseline && (!std::strcmp(name, "probe") || !std::strcmp(name, "indirect"));
    std::string path = std::string(argv[2]) + "/" + name + ".verifier";
    FILE *stream = std::fopen(path.c_str(), "wb"); if (!stream) return 5;
    std::fwrite(log.data(), 1, strnlen(log.data(), log.size()), stream); std::fclose(stream);
    bool passed = (rc == 0) == expected; unsigned comparisons = 0, mismatches = 0;
    if (!rc) {
      int map = -1; bpf_map *candidate;
      bpf_object__for_each_map(candidate, object)
        if (bpf_map__value_size(candidate) == sizeof(State) && std::strstr(bpf_map__name(candidate), ".bss"))
          map = bpf_map__fd(candidate);
      if (map < 0) return 6;
      unsigned key = 0;
      for (unsigned i = 0; i < 4096; ++i) {
        State state{i * 0x9e3779b97f4a7c15UL, (i + 1UL) << 47, 0, 0}; unsigned long ctx = 0;
        unsigned long x = state.first ^ state.second;
        if (bpf_map_update_elem(map, &key, &state, BPF_ANY)) return 7;
        bpf_test_run_opts run{}; run.sz = sizeof(run); run.ctx_in = &ctx; run.ctx_size_in = sizeof(ctx);
        if (bpf_prog_test_run_opts(bpf_program__fd(program), &run) || run.retval ||
            bpf_map_lookup_elem(map, &key, &state)) return 8;
        unsigned long expected_value = !std::strcmp(name, "probe") ? oracle(x) : x ^ 0xa5931234efab9876UL;
        mismatches += state.actual != expected_value || (!std::strcmp(name, "probe") && state.oracle != expected_value);
        ++comparisons;
      }
    }
    passed &= mismatches == 0; errors += !passed;
    std::printf("%s,%d,%d,%d,%u,%u\n", name, rc, expected, passed, comparisons, mismatches); std::fflush(stdout);
    bpf_object__close(object);
  }
  return errors ? 9 : 0;
}
