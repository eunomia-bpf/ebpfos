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
#include <random>
#include <utility>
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
int inline_entry(void *), shared_entry(void *);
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
static unsigned source_index(unsigned position, unsigned order) {
  // Each 128-record half contains sixteen records for each of eight callers.
  return order ? (position / 128) * 128 + (position % 8) * 16 + (position % 128) / 8 : position;
}
static Data input(unsigned cohort, unsigned order) {
  Data value = {}; value.observed = ~0UL;
  for (unsigned i = 0; i < INPUTS; ++i) {
    unsigned source = source_index(i, order);
    value.inputs[i].count = cohort == 0 ? 0 : cohort == 1 ? 15 : 112;
    value.inputs[i].selector = source >> 4;
    value.inputs[i].seed = source % 4 == 0 ? 0 : source % 4 == 1 ? 1 : source % 4 == 2 ? ~0UL : 0x9e3779b97f4a7c15UL;
  }
  return value;
}
using Permutation = std::array<unsigned, INPUTS>;
static Permutation shuffle(std::mt19937_64 &random) {
  Permutation indices;
  for (unsigned i = 0; i < INPUTS; ++i) indices[i] = i;
  for (unsigned i = INPUTS - 1; i; --i) {
    unsigned j = std::uniform_int_distribution<unsigned>(0, i)(random);
    std::swap(indices[i], indices[j]);
  }
  return indices;
}
static Data permute(const Data &source, const Permutation &indices) {
  Data value = {}; value.observed = ~0UL;
  for (unsigned i = 0; i < INPUTS; ++i) value.inputs[i] = source.inputs[indices[i]];
  return value;
}
static void printPermutation(const char *cohort, unsigned trial, unsigned phase, const Permutation &indices) {
  printf("permutation cohort=%s trial=%u phase=%u indices=", cohort, trial, phase);
  for (unsigned source : indices) printf("%02x", source);
  putchar('\n');
}
static Data oracle(Data value) {
  value.result = 0;
  for (unsigned i = 0; i < ITERATIONS; ++i) {
    auto in = value.inputs[i & (INPUTS-1)]; auto p = in.selector & (PATHS-1);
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
  constexpr std::array<const char *, 2> styles = {"inline", "shared"};
  const std::array<Native, 2> native = {inline_entry, shared_entry};
  std::array<bpf_object *, 2> objects;
  std::array<int, 2> programs, maps;
  for (unsigned k = 0; k < styles.size(); ++k) {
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
  constexpr std::array<const char *, 3> cohorts = {"zero", "small", "groups"};
  constexpr std::array<const char *, 4> orders = {"blocked", "interleaved", "shuffled_warm", "shuffled_fresh"};
  unsigned checked = 0;
  for (unsigned cohort = 0; cohort < cohorts.size(); ++cohort) {
    std::array<Data, 2> inputs = {input(cohort, 0), input(cohort, 1)};
    std::array<Data, 2> expectations = {oracle(inputs[0]), oracle(inputs[1])};
    unsigned key = 0;
    for (unsigned order = 0; order < 2; ++order) {
      printf("oracle cohort=%s order=%s iterations=%u expected=%lu expected_observed=%lu\n",
             cohorts[cohort], orders[order], ITERATIONS, expectations[order].result, expectations[order].observed);
      for (unsigned i = 0; i < INPUTS; ++i) {
        auto in = inputs[order].inputs[i];
        printf("input cohort=%s order=%s position=%u source_index=%u count=%lu seed=%lu selector=%lu\n",
               cohorts[cohort], orders[order], i, source_index(i, order), in.count, in.seed, in.selector);
      }
    }
    for (unsigned t = 0; t < trials; ++t) {
      std::mt19937_64 random(0x72616e646f6d0301ULL + cohort * trials + t);
      std::array<Data, 5> shuffled;
      for (unsigned phase = 0; phase < shuffled.size(); ++phase) {
        auto indices = shuffle(random);
        shuffled[phase] = permute(inputs[0], indices);
        printPermutation(cohorts[cohort], t, phase, indices);
      }
      Data shuffled_expected = oracle(shuffled[4]);
      auto baseline = measure(perf);
      auto native_baseline = measure(perf, empty_native);
      for (unsigned j = 0; j < 16; ++j) {
        unsigned which = (j + t) % 16, k = which % 2, order = which / 4;
        bool is_native = which % 4 >= 2;
        const Data &initial = order < 2 ? inputs[order] : shuffled[4];
        const Data &expected = order < 2 ? expectations[order] : shuffled_expected;
        auto install = [&](const Data &value) {
          if (is_native) memcpy(const_cast<Data *>(&native_data), &value, sizeof(value));
          else if (bpf_map_update_elem(maps[k], &key, &value, BPF_ANY)) { perror("table update"); exit(11); }
        };
        int attach = -1;
        if (!is_native) {
          attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
          if (attach < 0) { perror("attach"); return 13; }
        }
        unsigned long ctx[2] = {0, 39};
        for (unsigned warm = 0; warm < 4; ++warm) {
          install(order == 3 ? shuffled[warm] : initial);
          if (is_native) native[k](ctx); else syscall(SYS_getpid);
        }
        // Every variant receives a fresh table copy just before timing.
        install(initial);
        auto sample = measure(perf, is_native ? native[k] : nullptr);
        auto base = is_native ? native_baseline : baseline;
        if (attach >= 0) close(attach);
        Data output = {};
        if (is_native) memcpy(&output, const_cast<const Data *>(&native_data), sizeof(output));
        else if (bpf_map_lookup_elem(maps[k], &key, &output)) return 14;
        if (memcmp(output.inputs, initial.inputs, sizeof(initial.inputs)) ||
            output.result != expected.result || output.observed != expected.observed) {
          printf("mismatch cohort=%s order=%s kind=%s style=%s sum=%lu expected=%lu observed=%lu expected_observed=%lu\n",
                 cohorts[cohort], orders[order], is_native ? "native" : "bpf", styles[k], output.result,
                 expected.result, output.observed, expected.observed); return 15;
        }
        ++checked;
        printf("sample cohort=%s order=%s trial=%u position=%u kind=%s style=%s iterations=%u cycles_base=%ld cycles=%ld ticks_base=%ld ticks=%ld enabled=%ld running=%ld sum=%lu expected=%lu observed=%lu expected_observed=%lu\n",
               cohorts[cohort], orders[order], t, j, is_native ? "native" : "bpf", styles[k], ITERATIONS,
               base.cycles, sample.cycles, base.ticks, sample.ticks, sample.enabled,
               sample.running, output.result, expected.result, output.observed, expected.observed);
      }
    }
  }
  close(perf); for (auto *object : objects) bpf_object__close(object);
  std::string summary = "{\"rc\":0,\"stage\":\"shuffled-caller-timing\",\"correct_batches\":" + std::to_string(checked) + "}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
