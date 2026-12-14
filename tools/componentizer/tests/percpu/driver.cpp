// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <sched.h>
#include <string>
#include <vector>

int main(int argc, char **argv)
{
 if (argc != 4) return 2;
 bool load_only = !std::strcmp(argv[3], "unchecked") || !std::strcmp(argv[3], "bounded");
 bool indexed = load_only || !std::strcmp(argv[3], "joined");
 unsigned errors = 0;
 std::puts("route,load_rc,comparisons,failures");
 for (const char *name : {"existing", "selected", "merged", "joined"}) {
  if (indexed != (std::strcmp(name, "joined") == 0)) continue;
  auto *object = bpf_object__open_file(argv[1], nullptr);
  if (libbpf_get_error(object)) return 3;
  bpf_program *program, *selected = nullptr;
  bpf_object__for_each_program(program, object) {
   bool match = !std::strcmp(name, bpf_program__name(program));
   bpf_program__set_autoload(program, match);
   if (match) selected = program;
  }
  if (!selected) return 4;
  std::vector<char> log(1 << 20);
  bpf_program__set_log_buf(selected, log.data(), log.size());
  bpf_program__set_log_level(selected, 2);
  int rc = bpf_object__load(object);
  std::string path = std::string(argv[2]) + "/" + name + ".verifier";
  FILE *output = std::fopen(path.c_str(), "w");
  if (!output) return 5;
  std::fwrite(log.data(), 1, strnlen(log.data(), log.size()), output);
  std::fclose(output);
  if (load_only) {
   std::printf("%s,%d,0,0\n", name, rc);
   bpf_object__close(object);
   return 0;
  }
  unsigned comparisons = 0, failures = 0;
  if (!rc) {
   std::vector<unsigned char> code(65536);
   bpf_prog_info info{};
   info.jited_prog_insns = reinterpret_cast<unsigned long>(code.data());
   info.jited_prog_len = code.size();
   unsigned size = sizeof(info);
   if (bpf_prog_get_info_by_fd(bpf_program__fd(selected), &info, &size) ||
       !info.jited_prog_len || info.jited_prog_len > code.size()) return 8;
   path = std::string(argv[2]) + "/" + name + ".jit";
   output = std::fopen(path.c_str(), "wb");
   if (!output) return 9;
   std::fwrite(code.data(), 1, info.jited_prog_len, output);
   std::fclose(output);
  }
  if (!rc) for (unsigned cpu = 0; cpu < 4; ++cpu) {
   cpu_set_t mask;
   CPU_ZERO(&mask); CPU_SET(cpu, &mask);
   if (sched_setaffinity(0, sizeof(mask), &mask)) return 6;
   for (unsigned repeat = 0; repeat < 32; ++repeat) {
    unsigned expected = indexed ? (cpu + repeat / 2) % 4 : cpu;
    unsigned context[] = {indexed ? expected : repeat & 1, repeat & 1};
    bpf_test_run_opts run{};
    run.sz = sizeof(run); run.ctx_in = &context; run.ctx_size_in = sizeof(context);
    failures += bpf_prog_test_run_opts(bpf_program__fd(selected), &run) != 0 || run.retval != expected;
    ++comparisons;
   }
  }
  errors += rc != 0 || failures != 0;
  std::printf("%s,%d,%u,%u\n", name, rc, comparisons, failures);
  std::fflush(stdout);
  bpf_object__close(object);
 }
 return errors ? 7 : 0;
}
