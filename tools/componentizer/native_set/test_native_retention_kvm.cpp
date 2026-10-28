// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
struct State { unsigned long first, second, actual, oracle; };
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::vector<char> log(8 * 1024 * 1024);
  bpf_object_open_opts open{}; open.sz = sizeof(open);
  open.kernel_log_buf = log.data(); open.kernel_log_size = log.size(); open.kernel_log_level = 2;
  auto *object = bpf_object__open_file(argv[1], &open);
  if (libbpf_get_error(object)) return 3;
  auto *program = bpf_object__find_program_by_name(object, "probe");
  if (!program) return 4;
  bpf_program__set_log_buf(program, log.data(), log.size()); bpf_program__set_log_level(program, 2);
  int rc = bpf_object__load(object);
  FILE *verifier = std::fopen(argv[2], "wb"); if (!verifier) return 5;
  std::fwrite(log.data(), 1, strnlen(log.data(), log.size()), verifier); std::fclose(verifier);
  if (rc) { std::printf("load_rc,%d\n", rc); return 6; }
  int map = -1; bpf_map *candidate;
  bpf_object__for_each_map(candidate, object)
    if (bpf_map__value_size(candidate) == sizeof(State) && std::strstr(bpf_map__name(candidate), ".bss"))
      map = bpf_map__fd(candidate);
  if (map < 0) return 7;
  unsigned mismatches = 0, oracle_errors = 0, key = 0;
  for (unsigned i = 0; i < 4096; ++i) {
    State state{(i + 1UL) * 33, i * 71UL, 0, 0}; unsigned long ctx = 0;
    if (bpf_map_update_elem(map, &key, &state, BPF_ANY)) return 8;
    bpf_test_run_opts run{}; run.sz = sizeof(run); run.ctx_in = &ctx; run.ctx_size_in = sizeof(ctx);
    if (bpf_prog_test_run_opts(bpf_program__fd(program), &run) || run.retval ||
        bpf_map_lookup_elem(map, &key, &state)) return 9;
    oracle_errors += state.oracle != state.second * 17 + 3;
    mismatches += state.actual != state.oracle;
  }
  std::printf("loads,native_comparisons,oracle_errors,mismatches\n1,4096,%u,%u\n", oracle_errors, mismatches);
  bpf_object__close(object); return oracle_errors ? 10 : 0;
}
