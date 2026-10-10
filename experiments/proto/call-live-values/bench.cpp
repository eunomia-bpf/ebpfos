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

constexpr unsigned trials = 101, iterations = 1024;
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
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::string prefix = argv[2]; std::vector<char> log(8 * 1024 * 1024);
  LIBBPF_OPTS(bpf_object_open_opts, opts, .kernel_log_buf = log.data(),
              .kernel_log_size = log.size(), .kernel_log_level = 1);
  auto *obj = bpf_object__open_file(argv[1], &opts);
  if (libbpf_get_error(obj)) return 7;
  int rc = bpf_object__load(obj);
  writeFile(prefix + ".verifier", log.data(), strnlen(log.data(), log.size()));
  if (rc) { printf("load_rc=%d errno=%d\n", rc, errno); return 8; }
  constexpr std::array<unsigned, 5> live = {0, 2, 4, 8, 16};
  std::array<std::string, 10> names; std::array<int, 10> programs;
  for (unsigned k = 0; k < names.size(); ++k) {
    names[k] = std::string(k & 1 ? "call_" : "inline_") + std::to_string(live[k / 2]);
    auto *prog = bpf_object__find_program_by_name(obj, names[k].c_str()); if (!prog) return 9;
    programs[k] = bpf_program__fd(prog); dump(programs[k], prefix + "." + names[k]);
  }
  bpf_map *map = nullptr, *candidate;
  bpf_object__for_each_map(candidate, obj)
    if (bpf_map__is_internal(candidate) && bpf_map__value_size(candidate) == sizeof(Data)) map = candidate;
  if (!map) return 10;
  Data data = {}; unsigned key = 0;
  for (unsigned j = 0; j < 16; ++j) data.values[j] = 0x9e3779b97f4a7c15UL * (j + 1);
  std::array<unsigned long, 5> expected = {};
  for (unsigned k = 0; k < live.size(); ++k)
    for (unsigned i = 0; i < iterations; ++i) {
      unsigned long r = i ^ 1;
      for (unsigned j = 0; j < live[k]; ++j) r = (r ^ data.values[j]) * 33;
      expected[k] += r;
    }
  if (bpf_map_update_elem(bpf_map__fd(map), &key, &data, BPF_ANY)) return 11;
  perf_event_attr attr = {}; attr.size = sizeof(attr); attr.type = PERF_TYPE_HARDWARE;
  attr.config = PERF_COUNT_HW_CPU_CYCLES; attr.exclude_hv = 1;
  int perf = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
  if (perf < 0) { perror("perf_event_open"); return 12; }
  std::array<std::array<int64_t, trials>, 10> cycles, ticks;
  std::array<std::array<int64_t, trials>, 5> extra;
  for (unsigned t = 0; t < trials; ++t) {
    auto baseline = measure(perf);
    // Rotate pairs, alternate order within pairs, and retain every sample.
    for (unsigned j = 0; j < 5; ++j) {
      unsigned pair = (j + t) % 5;
      for (unsigned m = 0; m < 2; ++m) {
        unsigned k = pair * 2 + ((m + t) % 2);
        int attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
        if (attach < 0) { perror("attach"); return 13; }
        for (unsigned warm = 0; warm < 4; ++warm) syscall(SYS_getpid);
        auto sample = measure(perf); close(attach);
        if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &data) ||
            data.result != expected[pair] || data.touched != iterations - 1) {
          printf("comparison_failed name=%s result=%lu expected=%lu touched=%lu errno=%d\n",
                 names[k].c_str(), data.result, expected[pair], data.touched, errno);
          return 14;
        }
        cycles[k][t] = sample.cycles - baseline.cycles;
        ticks[k][t] = sample.ticks - baseline.ticks;
        printf("sample trial=%u pair_position=%u position=%u name=%s cycles_base=%ld cycles_entry=%ld ticks_base=%ld ticks_entry=%ld sum=%lu touched=%lu\n",
               t, j, m, names[k].c_str(), baseline.cycles, sample.cycles,
               baseline.ticks, sample.ticks, data.result, data.touched);
      }
      extra[pair][t] = cycles[pair * 2 + 1][t] - cycles[pair * 2][t];
    }
  }
  for (unsigned k = 0; k < names.size(); ++k)
    printf("result name=%s cycles_per_iteration=%.6f ticks_per_iteration=%.6f samples=%u iterations=%u\n",
           names[k].c_str(), double(median(cycles[k])) / iterations,
           double(median(ticks[k])) / iterations, trials, iterations);
  for (unsigned k = 0; k < live.size(); ++k)
    printf("paired live=%u extra_cycles=%.6f sum=%lu\n", live[k],
           double(median(extra[k])) / iterations, expected[k]);
  close(perf); bpf_object__close(obj);
  std::string summary = "{\"rc\":0,\"stage\":\"live-values-timing\",\"correct_batches\":1010}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
