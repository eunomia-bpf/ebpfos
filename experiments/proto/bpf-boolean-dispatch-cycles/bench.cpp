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
#include <random>
#include <utility>
#include <linux/perf_event.h>
#include <x86intrin.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
extern "C" {
#define data native_data
#include "shared.h"
#undef data
volatile Data native_data = {};
int tree_inline_entry(void *), guard_inline_entry(void *), hint_inline_entry(void *);
int tree_shared_entry(void *), guard_shared_entry(void *), hint_shared_entry(void *);
}
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *f = fopen(name.c_str(), "wb");
  if (!f || fwrite(bytes, 1, size, f) != size || fclose(f)) { perror("writeFile"); exit(2); }
}
using Native = int (*)(void *);
struct Counter { uint64_t cycles, enabled, running; };
static Counter counter(int fd) {
  Counter value;
  if (read(fd, &value, sizeof(value)) != sizeof(value)) { perror("perf read"); exit(3); }
  return value;
}
static uint64_t start() { _mm_lfence(); return __rdtsc(); }
static uint64_t stop() { unsigned aux; auto t = __rdtscp(&aux); _mm_lfence(); return t; }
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
static Data input(unsigned cohort, unsigned distribution) {
  Data value = {}; value.observed = ~0UL;
  for (unsigned i = 0; i < INPUTS; ++i) {
    value.inputs[i].count = cohort == 0 ? 0 : 112;
    unsigned p = i < 228 ? 0 : 1 + (i - 228) / 4;
    if (distribution == 1 && (p == 0 || p == 7)) p = 7 - p;
    value.inputs[i].selector = p;
    value.inputs[i].seed = i % 4 == 0 ? 0 : i % 4 == 1 ? 1 : i % 4 == 2 ? ~0UL : 0x9e3779b97f4a7c15UL;
  }
  return value;
}
static Data oracle(Data value, unsigned callers) {
  value.result = 0;
  for (unsigned i = 0; i < ITERATIONS; ++i) {
    auto in = value.inputs[i & (INPUTS-1)]; auto p = in.selector & (callers-1);
    auto n = in.count & 127UL; auto x = in.seed ^ MIX(p);
    for (unsigned long j = 0; j < n; ++j) {
      x = x * 1664525UL + 1013904223UL; value.observed = x;
    }
    value.result += x + TAG(p);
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
static void printPermutation(const char *cohort, unsigned trial, const Permutation &indices) {
  printf("permutation cohort=%s trial=%u indices=", cohort, trial);
  for (unsigned source : indices) printf("%02x", source);
  putchar('\n');
}
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::string prefix = argv[2], combinedLog;
  constexpr std::array<const char *, 6> styles = {
    "tree_inline", "guard_inline", "hint_inline", "tree_shared", "guard_shared", "hint_shared"};
  const std::array<Native, 6> native = {tree_inline_entry, guard_inline_entry, hint_inline_entry,
                                     tree_shared_entry, guard_shared_entry, hint_shared_entry};
  std::array<bpf_object *, 6> objects;
  std::array<int, 6> programs, maps;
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
  constexpr std::array<const char *, 2> cohorts = {"zero", "groups"};
  constexpr std::array<const char *, 2> distributions = {"hot0", "hot7"};
  constexpr std::array<const char *, 2> bodyStyles = {"inline", "shared"};
  constexpr std::array<const char *, 3> dispatches = {"tree", "guard", "hint"};
  constexpr unsigned trials = 101;
  unsigned checked = 0;
  for (unsigned c = 0; c < cohorts.size(); ++c) {
    std::array<Data, 2> source = {input(c, 0), input(c, 1)};
    for (unsigned d = 0; d < distributions.size(); ++d) {
      for (unsigned i = 0; i < INPUTS; ++i)
        printf("input cohort=%s distribution=%s source_index=%u count=%lu seed=%lu selector=%lu\n",
               cohorts[c], distributions[d], i, source[d].inputs[i].count,
               source[d].inputs[i].seed, source[d].inputs[i].selector);
    }
    for (unsigned t = 0; t < trials; ++t) {
      std::mt19937_64 random(0x72616e646f6d0401ULL + c * trials + t);
      auto indices = shuffle(random); printPermutation(cohorts[c], t, indices);
      std::array<Data, 2> shuffled = {permute(source[0], indices), permute(source[1], indices)};
      std::array<Data, 2> expected = {oracle(shuffled[0], 8), oracle(shuffled[1], 8)};
      auto baseline = measure(perf);
      auto native_baseline = measure(perf, empty_native);
      for (unsigned j = 0; j < 24; ++j) {
        unsigned which = (j + t) % 24, k = which % 6, d = which / 12;
        bool is_native = (which / 6) % 2;
        unsigned key = 0; int attach = -1;
        if (is_native) memcpy(const_cast<Data *>(&native_data), &shuffled[d], sizeof(Data));
        else {
          if (bpf_map_update_elem(maps[k], &key, &shuffled[d], BPF_ANY)) return 11;
          attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
          if (attach < 0) { perror("attach"); return 13; }
        }
        unsigned long ctx[2] = {0,39};
        for (unsigned warm = 0; warm < 4; ++warm)
          if (is_native) native[k](ctx); else syscall(SYS_getpid);
        auto sample = measure(perf, is_native ? native[k] : nullptr);
        auto base = is_native ? native_baseline : baseline;
        if (attach >= 0) close(attach);
        Data output = {};
        if (is_native) memcpy(&output, const_cast<const Data *>(&native_data), sizeof(output));
        else if (bpf_map_lookup_elem(maps[k], &key, &output)) return 14;
        if (memcmp(output.inputs, shuffled[d].inputs, sizeof(output.inputs)) ||
            output.result != expected[d].result || output.observed != expected[d].observed) {
          printf("mismatch style=%s cohort=%s distribution=%s kind=%s\n", styles[k], cohorts[c],
                 distributions[d], is_native ? "native" : "bpf"); return 15;
        }
        ++checked;
        printf("sample cohort=%s distribution=%s kind=%s style=%s dispatch=%s trial=%u position=%u iterations=%u cycles_base=%ld cycles=%ld ticks_base=%ld ticks=%ld enabled=%ld running=%ld base_enabled=%ld base_running=%ld sum=%lu expected=%lu observed=%lu expected_observed=%lu inputs_unchanged=1\n",
               cohorts[c], distributions[d], is_native ? "native" : "bpf", bodyStyles[k/3], dispatches[k%3],
               t, j, ITERATIONS, base.cycles, sample.cycles, base.ticks, sample.ticks, sample.enabled,
               sample.running, base.enabled, base.running, output.result, expected[d].result,
               output.observed, expected[d].observed);
      }
    }
  }
  close(perf);
  for (auto *object : objects) bpf_object__close(object);
  std::string summary = "{\"rc\":0,\"stage\":\"boolean-dispatch-cycles\",\"correct_batches\":" + std::to_string(checked) + "}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
