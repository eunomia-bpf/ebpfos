#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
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
extern "C" {
#define data native_data
#include "shared.h"
#undef data
volatile Data native_data = {};
int inline_entry(void *), chunks_entry(void *), hybrid_entry(void *);
}
constexpr unsigned trials = 101;
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *f = fopen(name.c_str(), "wb");
  if (!f || fwrite(bytes, 1, size, f) != size || fclose(f)) { perror("writeFile"); exit(2); }
}
struct Counter { uint64_t cycles, enabled, running; };
static Counter counter(int fd) {
  Counter value;
  if (read(fd, &value, sizeof(value)) != sizeof(value)) { perror("perf read"); exit(3); }
  return value;
}
static uint64_t start() { _mm_lfence(); return __rdtsc(); }
static uint64_t stop() { unsigned aux; auto t = __rdtscp(&aux); _mm_lfence(); return t; }
using Native = int (*)(void *);
__attribute__((noinline)) static int empty_native(void *) { asm volatile("" ::: "memory"); return 0; }
struct Sample { int64_t cycles, ticks, enabled, running; };
static Sample measure(int perf, Native native = nullptr) {
  unsigned long ctx[2] = {0, 39};
  auto c = counter(perf); auto s = start();
  if (native) native(ctx); else syscall(SYS_getpid);
  auto ticks = stop() - s; auto after = counter(perf);
  return {int64_t(after.cycles-c.cycles), int64_t(ticks),
          int64_t(after.enabled-c.enabled), int64_t(after.running-c.running)};
}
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
  fprintf(meta, "{\"translated_slots\":%u,\"jit_bytes\":%u,\"functions\":[",
          info.xlated_prog_len / 8, info.jited_prog_len);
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
static Data oracle(Data value) {
#define MASK(p, m) m,
  const unsigned long masks[] = {BOUND_CASES(MASK)};
#undef MASK
  value.result = 0;
  for (unsigned i = 0; i < ITERATIONS; ++i) {
    auto in = value.inputs[i & (INPUTS-1)]; auto p = in.selector & (PATHS-1);
    auto n = in.count & masks[p]; auto x = in.seed ^ MIX(p);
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
  constexpr std::array<const char *, 3> styles = {"inline", "chunks", "hybrid"};
  const std::array<Native, 3> native = {inline_entry, chunks_entry, hybrid_entry};
  std::array<bpf_object *, 3> objects;
  std::array<int, 3> programs, maps;
  for (unsigned k = 0; k < 3; ++k) {
    std::vector<char> log(8 * 1024 * 1024);
    bpf_object_open_opts opts = {}; opts.sz = sizeof(opts); opts.kernel_log_buf = log.data();
    opts.kernel_log_size = log.size(); opts.kernel_log_level = 1;
    objects[k] = bpf_object__open_file(argv[1], &opts);
    if (libbpf_get_error(objects[k])) return 7;
    auto name = std::string(styles[k]) + "_entry";
    bpf_program *prog;
    bpf_object__for_each_program(prog, objects[k])
      bpf_program__set_autoload(prog, std::string(bpf_program__name(prog)) == name);
    errno = 0; int rc = bpf_object__load(objects[k]), saved_errno = errno;
    std::string text(log.data(), strnlen(log.data(), log.size()));
    writeFile(prefix + "." + styles[k] + ".verifier", text.data(), text.size());
    combinedLog += name + "\n" + text;
    writeFile(prefix + ".verifier", combinedLog.data(), combinedLog.size());
    printf("load style=%s rc=%d errno=%d\n", styles[k], rc, saved_errno);
    if (rc) return 8;
    prog = bpf_object__find_program_by_name(objects[k], name.c_str());
    if (!prog) return 9;
    programs[k] = bpf_program__fd(prog); dump(programs[k], objects[k], prefix + "." + styles[k]);
    auto *map = bpf_object__find_map_by_name(objects[k], ".data");
    if (!map) return 10; maps[k] = bpf_map__fd(map);
  }
  perf_event_attr attr = {}; attr.size = sizeof(attr); attr.type = PERF_TYPE_HARDWARE;
  attr.config = PERF_COUNT_HW_CPU_CYCLES; attr.exclude_hv = 1;
  attr.read_format = PERF_FORMAT_TOTAL_TIME_ENABLED | PERF_FORMAT_TOTAL_TIME_RUNNING;
  int perf = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
  if (perf < 0) { perror("perf_event_open"); return 12; }
  char clock[128] = {};
  FILE *f = fopen("/sys/devices/system/clocksource/clocksource0/current_clocksource", "r");
  if (f) { if (fgets(clock, sizeof(clock), f)) clock[strcspn(clock, "\r\n")] = 0; fclose(f); }
  printf("timer perf_type=hardware config=cpu_cycles task=user_kernel exclude_hv=1 tsc_ticks=separate clocksource=%s\n", clock);
  constexpr std::array<const char *, 4> cohorts = {"zero", "remainder", "groups", "mixed"};
  unsigned checked = 0;
  for (unsigned cohort = 0; cohort < cohorts.size(); ++cohort) {
    Data initial = input(cohort), expected = oracle(initial); unsigned key = 0;
    memcpy(const_cast<Data *>(&native_data), &initial, sizeof(initial));
    for (int map : maps) if (bpf_map_update_elem(map, &key, &initial, BPF_ANY)) return 11;
    printf("oracle cohort=%s iterations=%u expected=%lu expected_observed=%lu\n",
           cohorts[cohort], ITERATIONS, expected.result, expected.observed);
    for (unsigned t = 0; t < trials; ++t) {
      auto baseline = measure(perf);
      auto native_baseline = measure(perf, empty_native);
      for (unsigned j = 0; j < 6; ++j) {
        unsigned which = (j + t) % 6, k = which % 3; bool is_native = which >= 3;
        int attach = -1;
        if (!is_native) {
          attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
          if (attach < 0) { perror("attach"); return 13; }
        }
        unsigned long ctx[2] = {0, 39};
        for (unsigned warm = 0; warm < 4; ++warm)
          if (is_native) native[k](ctx); else syscall(SYS_getpid);
        auto sample = measure(perf, is_native ? native[k] : nullptr);
        auto base = is_native ? native_baseline : baseline;
        if (attach >= 0) close(attach);
        Data output = {};
        if (is_native) memcpy(&output, const_cast<const Data *>(&native_data), sizeof(output));
        else if (bpf_map_lookup_elem(maps[k], &key, &output)) return 14;
        if (memcmp(output.inputs, initial.inputs, sizeof(initial.inputs)) ||
            output.result != expected.result || output.observed != expected.observed) {
          printf("mismatch cohort=%s kind=%s style=%s sum=%lu expected=%lu observed=%lu expected_observed=%lu\n",
                 cohorts[cohort], is_native ? "native" : "bpf", styles[k], output.result,
                 expected.result, output.observed, expected.observed); return 15;
        }
        ++checked;
        printf("sample cohort=%s trial=%u position=%u kind=%s style=%s iterations=%u cycles_base=%ld cycles=%ld ticks_base=%ld ticks=%ld enabled=%ld running=%ld sum=%lu expected=%lu observed=%lu expected_observed=%lu\n",
               cohorts[cohort], t, j, is_native ? "native" : "bpf", styles[k], ITERATIONS,
               base.cycles, sample.cycles, base.ticks, sample.ticks, sample.enabled,
               sample.running, output.result, expected.result, output.observed, expected.observed);
      }
    }
  }
  close(perf); for (auto *object : objects) bpf_object__close(object);
  std::string summary = "{\"rc\":0,\"stage\":\"volatile-loop-timing\",\"correct_batches\":" + std::to_string(checked) + "}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
