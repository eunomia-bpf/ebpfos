#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
#include "shared.h"
#ifndef VERIFIER_LOG_LEVEL
#define VERIFIER_LOG_LEVEL 1
#endif
#ifndef VERIFIER_LOG_BYTES
#define VERIFIER_LOG_BYTES (8 * 1024 * 1024)
#endif
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *file = fopen(name.c_str(), "wb");
  if (!file || fwrite(bytes, 1, size, file) != size || fclose(file)) { perror("writeFile"); exit(2); }
}
__attribute__((noinline)) static unsigned long native(unsigned long n, unsigned long x, volatile unsigned long *observed) {
  for (unsigned long i = 0; i < n; ++i) {
    x = x * 1664525UL + 1013904223UL;
    *observed = x;
  }
  return x;
}
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::string prefix = argv[2];
  unsigned mode = std::stoul(prefix.substr(prefix.find_last_of('/') + 1));
  if (mode >= 8) return 2;
  const unsigned paths = PATHS, shape = mode / 4;
#define ASC(i, a, d) a,
#define DESC(i, a, d) d,
  constexpr unsigned long ascending[] = {BOUND_CASES(ASC)};
  constexpr unsigned long descending[] = {BOUND_CASES(DESC)};
#undef ASC
#undef DESC
  std::vector<char> log(VERIFIER_LOG_BYTES);
  bpf_object_open_opts options = {};
  options.sz = sizeof(options); options.kernel_log_buf = log.data();
  options.kernel_log_size = log.size(); options.kernel_log_level = VERIFIER_LOG_LEVEL;
  auto *object = bpf_object__open_file(argv[1], &options);
  if (libbpf_get_error(object)) { fprintf(stderr, "open failed\n"); return 3; }
  errno = 0; int loaded = bpf_object__load(object), saved_errno = errno;
  writeFile(prefix + ".verifier", log.data(), strnlen(log.data(), log.size()));
  unsigned checked = 0, translated = 0, jit_bytes = 0;
  std::string function_offsets = "[";
  std::string function_names = "[";
  if (!loaded) {
    auto *program = bpf_object__find_program_by_name(object, "entry");
    auto *map = bpf_object__find_map_by_name(object, ".data");
    if (!program || !map) return 4;
    int fd = bpf_program__fd(program); bpf_prog_info info = {}; unsigned size = sizeof(info);
    if (bpf_obj_get_info_by_fd(fd, &info, &size)) return 5;
    translated = info.xlated_prog_len / 8; jit_bytes = info.jited_prog_len;
    std::vector<unsigned char> bytes(info.xlated_prog_len);
    bpf_prog_info translated_info = {}; translated_info.xlated_prog_len = bytes.size();
    translated_info.xlated_prog_insns = reinterpret_cast<unsigned long>(bytes.data());
    std::vector<bpf_func_info> functions(info.nr_func_info);
    translated_info.nr_func_info = functions.size();
    translated_info.func_info_rec_size = sizeof(bpf_func_info);
    translated_info.func_info = reinterpret_cast<unsigned long>(functions.data());
    size = sizeof(translated_info);
    if (bpf_obj_get_info_by_fd(fd, &translated_info, &size)) return 6;
    writeFile(prefix + ".xlated", bytes.data(), translated_info.xlated_prog_len);
    for (unsigned i = 0; i < translated_info.nr_func_info; ++i) {
      if (i) function_offsets += ",";
      function_offsets += std::to_string(functions[i].insn_off);
      auto *type = btf__type_by_id(bpf_object__btf(object), functions[i].type_id);
      const char *name = type ? btf__name_by_offset(bpf_object__btf(object), type->name_off) : "";
      if (i) function_names += ",";
      function_names += "\"" + std::string(name ? name : "") + "\"";
    }
    int attach = bpf_raw_tracepoint_open("sys_enter", fd);
    if (attach < 0) { perror("attach"); return 7; }
    for (unsigned selector = 0; selector < paths; ++selector)
      for (unsigned c = 0; c < 256; ++c) for (unsigned seed = 0; seed < 4; ++seed) {
      Data input = {c < 128 ? c : ~0UL - (c - 128),
                    seed == 0 ? 0 : seed == 1 ? 1 : seed == 2 ? ~0UL : 0x9e3779b97f4a7c15UL,
                    c < 128 ? selector : ~0UL - selector, 0, ~0UL};
      auto selected = input.selector & (paths - 1);
      auto mask = shape == 0 ? ascending[selected] : descending[selected];
      mask |= 64UL;
      auto count = input.count & mask;
      volatile unsigned long expected_observed = input.observed;
      auto expected = native(count, input.seed ^ MIX(selected), &expected_observed) + TAG(selected);
      unsigned key = 0;
      if (bpf_map_update_elem(bpf_map__fd(map), &key, &input, BPF_ANY)) return 8;
      syscall(SYS_getpid);
      Data output = {};
      if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &output)) return 9;
      if (output.count != input.count || output.seed != input.seed || output.selector != input.selector || output.result != expected || output.observed != expected_observed) {
        printf("mismatch mode=%u count=%lu seed=%lu selector=%lu got=%lu expected=%lu observed=%lu expected_observed=%lu\n",
               mode, input.count, input.seed, input.selector, output.result, expected, output.observed, expected_observed); return 10;
      }
      ++checked;
      printf("comparison mode=%u raw_count=%lu count=%lu seed=%lu raw_selector=%lu selected=%lu got=%lu expected=%lu observed=%lu expected_observed=%lu\n",
             mode, input.count, count, input.seed, input.selector, selected, output.result, expected, output.observed, expected_observed);
    }
    close(attach);
  }
  printf("result mode=%u load_rc=%d errno=%d comparisons=%u translated_slots=%u jit_bytes=%u\n",
         mode, loaded, saved_errno, checked, translated, jit_bytes);
  function_offsets += "]";
  function_names += "]";
  char summary[1024];
  int size = snprintf(summary, sizeof(summary),
      "{\"rc\":%d,\"stage\":\"stock-loop-volatile-group-outlining\",\"mode\":%u,\"errno\":%d,\"comparisons\":%u,\"translated_slots\":%u,\"jit_bytes\":%u,\"function_offsets\":%s,\"function_names\":%s}\n",
      loaded, mode, saved_errno, checked, translated, jit_bytes, function_offsets.c_str(), function_names.c_str());
  writeFile(prefix + ".json", summary, size);
  bpf_object__close(object);
  // Rejection is an observation; the guest continues with the other fixtures.
  return 0;
}
