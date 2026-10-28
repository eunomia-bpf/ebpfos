// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

struct State { unsigned long input, result; };
static const unsigned long values[] = {
 0x751fc023ab6095d1UL, 0xa9310d54fca720e6UL,
 0x24fb89a163d05ce7UL, 0xe8ac3719265bd004UL,
 0x5902d6cfe431ab87UL, 0x807b15d2ac639ef0UL,
 0x632ae7d45f901bc8UL, 0xbf04c8593a76de21UL,
};
int main(int argc, char **argv)
{
 if (argc != 3 && argc != 4) return 2;
 bool baseline = argc == 4 && !std::strcmp(argv[3], "--baseline");
 unsigned errors = 0;
 std::puts("program,load_rc,expected_admission,passed,comparisons,failures");
 for (const char *name : {"frame256", "frame1024", "frame4096", "frame8192",
                          "nested", "over_budget", "nested_over_budget", "bad_precision", "linked_precision"}) {
  auto *object = bpf_object__open_file(argv[1], nullptr);
  if (libbpf_get_error(object)) return 3;
  bpf_program *program, *selected = nullptr;
  bpf_object__for_each_program(program, object) {
   bool match = !std::strcmp(name, bpf_program__name(program));
   bpf_program__set_autoload(program, match);
   if (match) selected = program;
  }
  if (!selected) return 4;
  std::vector<char> log(2 << 20);
  bpf_program__set_log_buf(selected, log.data(), log.size());
  bpf_program__set_log_level(selected, 2);
  int rc = bpf_object__load(object);
  bool expected = baseline ? !std::strcmp(name, "frame256") :
      std::strcmp(name, "over_budget") && std::strcmp(name, "nested_over_budget") &&
      std::strcmp(name, "bad_precision");
  std::string path = std::string(argv[2]) + "/" + name + ".verifier";
  FILE *output = std::fopen(path.c_str(), "w");
  if (!output) return 5;
  std::fwrite(log.data(), 1, strnlen(log.data(), log.size()), output);
  std::fclose(output);
  unsigned comparisons = 0, failures = 0;
  if (!rc && expected) {
   std::vector<unsigned char> code(65536);
   bpf_prog_info info{};
   info.jited_prog_insns = reinterpret_cast<unsigned long>(code.data());
   info.jited_prog_len = code.size();
   unsigned size = sizeof(info);
   if (bpf_prog_get_info_by_fd(bpf_program__fd(selected), &info, &size) ||
       !info.jited_prog_len || info.jited_prog_len > code.size()) return 10;
   path = std::string(argv[2]) + "/" + name + ".jit";
   output = std::fopen(path.c_str(), "wb");
   if (!output) return 11;
   std::fwrite(code.data(), 1, info.jited_prog_len, output);
   std::fclose(output);
   int map = -1;
   bpf_map *candidate;
   bpf_object__for_each_map(candidate, object)
    if (bpf_map__value_size(candidate) == sizeof(State) &&
        std::strstr(bpf_map__name(candidate), ".bss")) map = bpf_map__fd(candidate);
   if (map < 0) return 6;
   unsigned key = 0;
   for (unsigned i = 0; i < 256; ++i) {
    State state{i * 0x9e3779b97f4a7c15UL ^ ((i + 1UL) << 47), 0};
    if (!std::strcmp(name, "linked_precision") && i < 16) state.input = i;
    unsigned long expected_result = values[state.input & 7] ^
        (!std::strcmp(name, "nested") ? state.input : 0xa35912f0e4b76c8dUL);
    if (!std::strcmp(name, "linked_precision"))
     expected_result = state.input < 8 ? values[state.input] : 0;
    if (bpf_map_update_elem(map, &key, &state, BPF_ANY)) return 7;
    unsigned long context = 0;
    bpf_test_run_opts run{};
    run.sz = sizeof(run); run.ctx_in = &context; run.ctx_size_in = sizeof(context);
    if (bpf_prog_test_run_opts(bpf_program__fd(selected), &run) || run.retval ||
        bpf_map_lookup_elem(map, &key, &state)) return 8;
    failures += state.result != expected_result;
    ++comparisons;
   }
  }
  bool passed = (rc == 0) == expected && !failures;
  errors += !passed;
  std::printf("%s,%d,%d,%d,%u,%u\n", name, rc, expected, passed, comparisons, failures);
  std::fflush(stdout);
  bpf_object__close(object);
 }
 return errors ? 9 : 0;
}
