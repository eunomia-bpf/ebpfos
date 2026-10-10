#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <linux/perf_event.h>
#include <string>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
#include <x86intrin.h>

constexpr unsigned trials = 101, iterations = 4096;
#include "shared.h"
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *f = fopen(name.c_str(), "wb");
  if (!f || fwrite(bytes, 1, size, f) != size || fclose(f)) {
    perror("writeFile"); exit(2);
  }
}
static uint64_t counter(int fd) {
  uint64_t value;
  if (read(fd, &value, sizeof(value)) != sizeof(value)) { perror("perf read"); exit(3); }
  return value;
}
static uint64_t start() { _mm_lfence(); return __rdtsc(); }
static uint64_t stop() { unsigned aux; auto t = __rdtscp(&aux); _mm_lfence(); return t; }
struct Sample { int64_t cycles, ticks; };
static Sample measure(int perf) {
  auto c = counter(perf), s = start();
  syscall(SYS_getpid);
  auto ticks = stop() - s, cycles = counter(perf) - c;
  return {int64_t(cycles), int64_t(ticks)};
}
static void dump(int fd, const std::string &prefix) {
  bpf_prog_info sizes = {}; unsigned size = sizeof(sizes);
  if (bpf_obj_get_info_by_fd(fd, &sizes, &size)) { perror("info sizes"); exit(4); }
  std::vector<unsigned char> jit(sizes.jited_prog_len), xlated(sizes.xlated_prog_len);
  std::vector<uint32_t> lengths(sizes.nr_jited_func_lens);
  std::vector<uint64_t> addresses(sizes.nr_jited_ksyms);
  // Every nonzero length has its corresponding buffer in this fresh query.
  bpf_prog_info info = {};
  info.jited_prog_len = jit.size(); info.jited_prog_insns = uintptr_t(jit.data());
  info.xlated_prog_len = xlated.size(); info.xlated_prog_insns = uintptr_t(xlated.data());
  info.nr_jited_func_lens = lengths.size(); info.jited_func_lens = uintptr_t(lengths.data());
  info.nr_jited_ksyms = addresses.size(); info.jited_ksyms = uintptr_t(addresses.data());
  size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) { perror("info bytes"); exit(5); }
  if (!info.jited_prog_len || info.nr_jited_func_lens != info.nr_jited_ksyms) exit(6);
  writeFile(prefix + ".xlated", xlated.data(), info.xlated_prog_len);
  FILE *meta = fopen((prefix + ".meta.json").c_str(), "w"); if (!meta) exit(2);
  fprintf(meta, "{\"translated_instructions\":%u,\"jit_bytes\":%u,\"functions\":[",
          info.xlated_prog_len / 8, info.jited_prog_len);
  size_t offset = 0;
  for (unsigned i = 0; i < info.nr_jited_func_lens; ++i) {
    if (offset + lengths[i] > info.jited_prog_len) exit(6);
    writeFile(prefix + ".f" + std::to_string(i) + ".bin", jit.data() + offset, lengths[i]);
    fprintf(meta, "%s{\"index\":%u,\"address\":%llu,\"bytes\":%u}", i ? "," : "",
            i, (unsigned long long)addresses[i], lengths[i]);
    offset += lengths[i];
  }
  fputs("]}\n", meta); fclose(meta);
  if (offset != info.jited_prog_len) exit(6);
}
template<typename T> static T median(std::array<T, trials> values) {
  std::sort(values.begin(), values.end()); return values[trials / 2];
}
static unsigned long oracle(unsigned long x) {
  if ((x & 255) != 255) return x ^ 1;
  unsigned long sum = 0;
  for (unsigned i = 0; i < 16; ++i) sum = sum * 33 ^ (x + i * 13);
  return sum;
}
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::string prefix = argv[2];
  constexpr std::array<const char *, 2> names = {"inline_cold", "outlined_cold"};
  std::array<bpf_object *, 2> objects;
  std::array<int, 2> programs, maps;
  std::string combinedLog;
  for (unsigned k = 0; k < 2; ++k) {
    std::vector<char> log(8 * 1024 * 1024);
    LIBBPF_OPTS(bpf_object_open_opts, opts, .kernel_log_buf = log.data(),
                .kernel_log_size = log.size(), .kernel_log_level = 1);
    objects[k] = bpf_object__open_file(argv[1], &opts);
    if (libbpf_get_error(objects[k])) return 7;
    bpf_program *prog;
    bpf_object__for_each_program(prog, objects[k])
      bpf_program__set_autoload(prog, std::string(bpf_program__name(prog)) == names[k]);
    int rc = bpf_object__load(objects[k]);
    std::string name = names[k], text(log.data(), strnlen(log.data(), log.size()));
    writeFile(prefix + "." + name + ".verifier", text.data(), text.size());
    combinedLog += name + "\n" + text;
    writeFile(prefix + ".verifier", combinedLog.data(), combinedLog.size());
    printf("load name=%s rc=%d errno=%d\n", names[k], rc, rc ? errno : 0);
    if (rc) return 8;
    prog = bpf_object__find_program_by_name(objects[k], names[k]);
    if (!prog) return 9;
    programs[k] = bpf_program__fd(prog); dump(programs[k], prefix + "." + name);
    maps[k] = -1;
    bpf_map *map;
    bpf_object__for_each_map(map, objects[k])
      if (bpf_map__is_internal(map) && bpf_map__value_size(map) == sizeof(Data))
        maps[k] = bpf_map__fd(map);
    if (maps[k] < 0) return 10;
  }
  perf_event_attr attr = {}; attr.size = sizeof(attr); attr.type = PERF_TYPE_HARDWARE;
  attr.config = PERF_COUNT_HW_CPU_CYCLES; attr.exclude_hv = 1;
  int perf = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
  if (perf < 0) { perror("perf_event_open"); return 12; }
  constexpr std::array<const char *, 3> cohorts = {"hot", "rare", "cold"};
  for (unsigned cohort = 0; cohort < cohorts.size(); ++cohort) {
    Data data = {}; unsigned key = 0; unsigned long expected = 0;
    for (unsigned i = 0; i < 256; ++i) {
      data.inputs[i] = cohort == 0 ? i % 255 : cohort == 1 ? i : 255;
      expected += oracle(data.inputs[i]) * (iterations / 256);
    }
    for (int map : maps) if (bpf_map_update_elem(map, &key, &data, BPF_ANY)) return 11;
    std::array<std::array<int64_t, trials>, 2> cycles, ticks;
    std::array<int64_t, trials> saving;
    for (unsigned t = 0; t < trials; ++t) {
      auto baseline = measure(perf);
      for (unsigned j = 0; j < 2; ++j) {
        unsigned k = (j + t) % 2;
        int attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
        if (attach < 0) { perror("attach"); return 13; }
        for (unsigned warm = 0; warm < 4; ++warm) syscall(SYS_getpid);
        auto sample = measure(perf); close(attach);
        if (bpf_map_lookup_elem(maps[k], &key, &data) || data.result != expected) {
          printf("comparison_failed cohort=%s name=%s result=%lu expected=%lu errno=%d\n",
                 cohorts[cohort], names[k], data.result, expected, errno); return 14;
        }
        cycles[k][t] = sample.cycles - baseline.cycles;
        ticks[k][t] = sample.ticks - baseline.ticks;
        printf("sample cohort=%s trial=%u position=%u name=%s cycles_base=%ld cycles_entry=%ld ticks_base=%ld ticks_entry=%ld sum=%lu\n",
               cohorts[cohort], t, j, names[k], baseline.cycles, sample.cycles,
               baseline.ticks, sample.ticks, data.result);
      }
      saving[t] = cycles[0][t] - cycles[1][t];
    }
    for (unsigned k = 0; k < 2; ++k)
      printf("result cohort=%s name=%s cycles_per_iteration=%.6f ticks_per_iteration=%.6f samples=%u iterations=%u\n",
             cohorts[cohort], names[k], double(median(cycles[k])) / iterations,
             double(median(ticks[k])) / iterations, trials, iterations);
    printf("paired cohort=%s outlining_saving=%.6f sum=%lu\n", cohorts[cohort],
           double(median(saving)) / iterations, expected);
  }
  close(perf); for (auto *object : objects) bpf_object__close(object);
  std::string summary = "{\"rc\":0,\"stage\":\"cold-outlining-timing\",\"correct_batches\":606}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
