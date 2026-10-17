#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
extern "C" {
#define data native_data
#include "shared.h"
#undef data
volatile Data native_data = {};
int combined_entry(void *);
#define DECLARE(p) int leaf##p##_entry(void *);
CALLER_CASES(DECLARE)
#undef DECLARE
}
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *f = fopen(name.c_str(), "wb");
  if (!f || fwrite(bytes, 1, size, f) != size || fclose(f)) { perror("writeFile"); exit(2); }
}
using Native = int (*)(void *);
static void dump(int fd, bpf_object *object, const std::string &prefix) {
  bpf_prog_info sizes = {}; unsigned size = sizeof(sizes);
  if (bpf_obj_get_info_by_fd(fd, &sizes, &size)) { perror("info sizes"); exit(4); }
  std::vector<unsigned char> jit(sizes.jited_prog_len), xlated(sizes.xlated_prog_len);
  std::vector<uint32_t> lengths(sizes.nr_jited_func_lens);
  std::vector<uint64_t> addresses(sizes.nr_jited_ksyms);
  std::vector<bpf_func_info> functions(sizes.nr_func_info);
  bpf_prog_info info = {};
  info.jited_prog_len = jit.size(); info.jited_prog_insns = uintptr_t(jit.data());
  info.xlated_prog_len = xlated.size(); info.xlated_prog_insns = uintptr_t(xlated.data());
  info.nr_jited_func_lens = lengths.size(); info.jited_func_lens = uintptr_t(lengths.data());
  info.nr_jited_ksyms = addresses.size(); info.jited_ksyms = uintptr_t(addresses.data());
  info.nr_func_info = functions.size(); info.func_info_rec_size = sizeof(bpf_func_info);
  info.func_info = uintptr_t(functions.data()); size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) { perror("info bytes"); exit(5); }
  if (!info.jited_prog_len || info.nr_jited_func_lens != info.nr_jited_ksyms ||
      info.nr_func_info != info.nr_jited_func_lens) exit(6);
  writeFile(prefix + ".xlated", xlated.data(), info.xlated_prog_len);
  FILE *meta = fopen((prefix + ".meta.json").c_str(), "w"); if (!meta) exit(2);
  fprintf(meta, "{\"program_id\":%u,\"translated_slots\":%u,\"jit_bytes\":%u,\"functions\":[",
          info.id, info.xlated_prog_len / 8, info.jited_prog_len);
  size_t offset = 0;
  for (unsigned i = 0; i < info.nr_jited_func_lens; ++i) {
    if (offset + lengths[i] > info.jited_prog_len) exit(6);
    auto *type = btf__type_by_id(bpf_object__btf(object), functions[i].type_id);
    const char *name = type ? btf__name_by_offset(bpf_object__btf(object), type->name_off) : "";
    writeFile(prefix + ".f" + std::to_string(i) + ".bin", jit.data() + offset, lengths[i]);
    fprintf(meta, "%s{\"index\":%u,\"name\":\"%s\",\"bpf_offset\":%u,\"address\":%llu,\"bytes\":%u}",
            i ? "," : "", i, name ? name : "", functions[i].insn_off,
            (unsigned long long)addresses[i], lengths[i]);
    offset += lengths[i];
  }
  fputs("]}\n", meta); fclose(meta);
  if (offset != info.jited_prog_len) exit(6);
}
static Data input(unsigned cohort) {
  Data value = {}; value.observed = ~0UL;
  for (unsigned i = 0; i < INPUTS; ++i) {
    value.inputs[i].count = cohort == 0 ? 0 : cohort == 1 ? 15 : cohort == 2 ? 112 : i & 127;
    value.inputs[i].selector = i >> 4;
    value.inputs[i].seed = i % 4 == 0 ? 0 : i % 4 == 1 ? 1 : i % 4 == 2 ? ~0UL : 0x9e3779b97f4a7c15UL;
  }
  return value;
}
static Data oracle(Data value, int target) {
  value.result = 0;
  for (unsigned i = 0; i < ITERATIONS; ++i) {
    auto in = value.inputs[i & (INPUTS-1)]; auto p = in.selector & (PATHS-1);
    if (target >= 0 && p != unsigned(target)) continue;
    auto n = in.count & 127UL; auto x = in.seed ^ MIX(p);
    for (unsigned long j = 0; j < n; ++j) {
      x = x * 1664525UL + 1013904223UL; value.observed = x;
    }
    value.result += x + TAG(p);
  }
  return value;
}
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::string prefix = argv[2], combinedLog;
  constexpr std::array<const char *, 9> styles = {
    "combined", "leaf0", "leaf1", "leaf2", "leaf3", "leaf4", "leaf5", "leaf6", "leaf7"};
  constexpr std::array<int, 9> targets = {-1,0,1,2,3,4,5,6,7};
  const std::array<Native, 9> native = {combined_entry, leaf0_entry, leaf1_entry, leaf2_entry,
    leaf3_entry, leaf4_entry, leaf5_entry, leaf6_entry, leaf7_entry};
  std::array<bpf_program *, 9> entries;
  std::array<int, 9> programs;
  std::array<std::vector<char>, 9> logs;
  bpf_object *object = bpf_object__open_file(argv[1], nullptr);
  if (libbpf_get_error(object)) return 7;
  for (unsigned k = 0; k < styles.size(); ++k) {
    auto name = std::string(styles[k]) + "_entry";
    entries[k] = bpf_object__find_program_by_name(object, name.c_str());
    if (!entries[k]) return 9;
    logs[k].resize(8 * 1024 * 1024);
    if (bpf_program__set_log_buf(entries[k], logs[k].data(), logs[k].size()) ||
        bpf_program__set_log_level(entries[k], 1)) return 7;
  }
  errno = 0; int rc = bpf_object__load(object), saved_errno = errno;
  for (unsigned k = 0; k < styles.size(); ++k) {
    std::string text(logs[k].data(), strnlen(logs[k].data(), logs[k].size()));
    writeFile(prefix + "." + styles[k] + ".verifier", text.data(), text.size());
    combinedLog += std::string(styles[k]) + "\n" + text;
  }
  writeFile(prefix + ".verifier", combinedLog.data(), combinedLog.size());
  printf("load object_rc=%d errno=%d\n", rc, saved_errno);
  if (rc) return 8;
  auto *map = bpf_object__find_map_by_name(object, ".data");
  if (!map) return 10;
  int map_fd = bpf_map__fd(map);
  bpf_map_info map_info = {}; unsigned info_size = sizeof(map_info);
  if (bpf_obj_get_info_by_fd(map_fd, &map_info, &info_size)) return 10;
  printf("map id=%u bytes=%u\n", map_info.id, map_info.value_size);
  for (unsigned k = 0; k < styles.size(); ++k) {
    programs[k] = bpf_program__fd(entries[k]);
    dump(programs[k], object, prefix + "." + styles[k]);
    printf("program style=%s fd=%d map_id=%u\n", styles[k], programs[k], map_info.id);
  }
  constexpr std::array<const char *, 4> cohorts = {"zero", "remainder", "groups", "mixed"};
  unsigned checked = 0;
  std::array<std::array<std::array<Data,2>,4>,9> outputs;
  for (unsigned k = 0; k < styles.size(); ++k) {
    for (unsigned cohort = 0; cohort < cohorts.size(); ++cohort) {
      Data initial = input(cohort), expected = oracle(initial, targets[k]); unsigned key = 0;
      for (unsigned kind = 0; kind < 2; ++kind) {
        bool is_native = kind == 1; Data output = {};
        if (is_native) {
          memcpy(const_cast<Data *>(&native_data), &initial, sizeof(initial));
          unsigned long ctx[2] = {0,39}; native[k](ctx);
          memcpy(&output, const_cast<const Data *>(&native_data), sizeof(output));
        } else {
          if (bpf_map_update_elem(map_fd, &key, &initial, BPF_ANY)) return 11;
          int attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
          if (attach < 0) { perror("attach"); return 13; }
          syscall(SYS_getpid); close(attach);
          if (bpf_map_lookup_elem(map_fd, &key, &output)) return 14;
        }
        if (memcmp(output.inputs, initial.inputs, sizeof(initial.inputs)) ||
            output.result != expected.result || output.observed != expected.observed) {
          printf("mismatch style=%s cohort=%s kind=%s\n", styles[k], cohorts[cohort], is_native ? "native" : "bpf"); return 15;
        }
        outputs[k][cohort][kind] = output;
        ++checked;
        printf("check style=%s target=%d cohort=%s kind=%s iterations=%u sum=%lu expected=%lu observed=%lu expected_observed=%lu inputs_unchanged=1\n",
               styles[k], targets[k], cohorts[cohort], is_native ? "native" : "bpf", ITERATIONS,
               output.result, expected.result, output.observed, expected.observed);
      }
    }
  }
  for (unsigned cohort = 0; cohort < cohorts.size(); ++cohort) {
    for (unsigned kind = 0; kind < 2; ++kind) {
      unsigned long sum = 0;
      for (unsigned k = 1; k < styles.size(); ++k) sum += outputs[k][cohort][kind].result;
      auto final = outputs[8][cohort][kind].observed;
      auto combined = outputs[0][cohort][kind];
      if (sum != combined.result || final != combined.observed) return 16;
      printf("aggregate cohort=%s kind=%s sum=%lu combined=%lu final=%lu combined_final=%lu\n",
             cohorts[cohort], kind ? "native" : "bpf", sum, combined.result, final, combined.observed);
    }
  }
  bpf_object__close(object);
  std::string summary = "{\"rc\":0,\"stage\":\"entry-helper-text-sharing\",\"correct_batches\":" + std::to_string(checked) + "}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
