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
int guard_inline_entry(void *);
}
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
struct Sample { int64_t cycles, ticks, enabled, running; };
static Sample measure(int perf) {
  auto c = counter(perf); auto s = start();
  syscall(SYS_getpid);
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
  Data value = {}; value.observed = ~0UL; value.records_minus_one = INPUTS - 1;
  for (unsigned i = 0; i < INPUTS; ++i) {
    value.inputs[i].count = cohort == 0 ? 0 : 112;
    unsigned base = i % BASE_INPUTS;
    unsigned p = base < 57 ? 0 : 1 + (base - 57);
    if (distribution == 1 && (p == 0 || p == 7)) p = 7 - p;
    value.inputs[i].selector = p;
    value.inputs[i].seed = i % 4 == 0 ? 0 : i % 4 == 1 ? 1 : i % 4 == 2 ? ~0UL : 0x9e3779b97f4a7c15UL;
  }
  return value;
}
static Data oracle(Data value, unsigned callers) {
  value.result = 0;
  for (unsigned i = 0; i < ((value.records_minus_one & (INPUTS-1)) + 1); ++i) {
    auto in = value.inputs[i & (INPUTS-1)]; auto p = in.selector & (callers-1);
    auto n = in.count & 127UL; auto x = in.seed ^ MIX(p);
    for (unsigned long j = 0; j < n; ++j) {
      x = x * 1664525UL + 1013904223UL; value.observed = x;
    }
    value.result += x + TAG(p);
  }
  return value;
}
using Permutation = std::array<unsigned, BASE_INPUTS>;
static Permutation shuffle(std::mt19937_64 &random) {
  Permutation indices;
  for (unsigned i = 0; i < BASE_INPUTS; ++i) indices[i] = i;
  for (unsigned i = BASE_INPUTS - 1; i; --i) {
    unsigned j = std::uniform_int_distribution<unsigned>(0, i)(random);
    std::swap(indices[i], indices[j]);
  }
  return indices;
}
static Data permute(const Data &source, const Permutation &indices) {
  Data value = {}; value.observed = ~0UL; value.records_minus_one = INPUTS - 1;
  for (unsigned i = 0; i < INPUTS; ++i) value.inputs[i] = source.inputs[indices[i % BASE_INPUTS]];
  return value;
}
static void printPermutation(const char *cohort, unsigned trial, unsigned phase, const Permutation &indices) {
  printf("permutation cohort=%s trial=%u phase=%u indices=", cohort, trial, phase);
  for (unsigned source : indices) printf("%02x", source);
  putchar('\n');
}
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::string prefix = argv[2], combinedLog;
  constexpr std::array<const char *, 6> styles = {
    "tree_inline", "guard_inline", "hint_inline", "tree_shared", "guard_shared", "hint_shared"};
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
  unsigned checked = 0, nativeChecked = 0;
  constexpr std::array<unsigned, 3> batches = {64, 128, 256};
  for (unsigned c = 0; c < cohorts.size(); ++c) {
    std::array<Data, 2> source = {input(c, 0), input(c, 1)};
    for (unsigned d = 0; d < distributions.size(); ++d) {
      for (unsigned i = 0; i < BASE_INPUTS; ++i)
        printf("input cohort=%s distribution=%s source_index=%u count=%lu seed=%lu selector=%lu\n",
               cohorts[c], distributions[d], i, source[d].inputs[i].count,
               source[d].inputs[i].seed, source[d].inputs[i].selector);
    }
    for (unsigned t = 0; t < trials; ++t) {
      std::mt19937_64 random(0x72616e646f6d0601ULL + c * trials + t);
      auto indices = shuffle(random); printPermutation(cohorts[c], t, 0, indices);
      std::array<Data, 2> warmup = {permute(source[0], indices), permute(source[1], indices)};
      std::array<std::array<Data, 3>, 2> selected, expected;
      for (unsigned d = 0; d < 2; ++d) {
        for (unsigned b = 0; b < batches.size(); ++b) {
          selected[d][b] = warmup[d]; selected[d][b].records_minus_one = batches[b] - 1;
          expected[d][b] = oracle(selected[d][b], 8);
          memcpy(const_cast<Data *>(&native_data), &selected[d][b], sizeof(Data));
          unsigned long ctx[2] = {0,39}; guard_inline_entry(ctx);
          Data output; memcpy(&output, const_cast<const Data *>(&native_data), sizeof(output));
          if (memcmp(output.inputs, selected[d][b].inputs, sizeof(output.inputs)) ||
              output.records_minus_one != selected[d][b].records_minus_one ||
              output.result != expected[d][b].result || output.observed != expected[d][b].observed) return 16;
          ++nativeChecked;
          printf("nativecheck cohort=%s distribution=%s batch=%u trial=%u sum=%lu expected=%lu observed=%lu expected_observed=%lu inputs_unchanged=1 length_unchanged=1\n",
                 cohorts[c], distributions[d], batches[b], t, output.result, expected[d][b].result, output.observed, expected[d][b].observed);
        }
      }
      auto baseline = measure(perf);
      for (unsigned j = 0; j < 36; ++j) {
        unsigned which = (j + t) % 36, k = which % 6, b = (which / 6) % 3, d = which / 18;
        unsigned key = 0;
        int attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
        if (attach < 0) { perror("attach"); return 13; }
        for (unsigned warm = 0; warm < 4; ++warm) {
          if (bpf_map_update_elem(maps[k], &key, &warmup[d], BPF_ANY)) return 11;
          syscall(SYS_getpid);
        }
        if (bpf_map_update_elem(maps[k], &key, &selected[d][b], BPF_ANY)) return 11;
        auto sample = measure(perf);
        close(attach);
        Data output = {};
        if (bpf_map_lookup_elem(maps[k], &key, &output)) return 14;
        if (memcmp(output.inputs, selected[d][b].inputs, sizeof(output.inputs)) ||
            output.records_minus_one != selected[d][b].records_minus_one ||
            output.result != expected[d][b].result || output.observed != expected[d][b].observed) {
          printf("mismatch style=%s cohort=%s distribution=%s batch=%u\n", styles[k], cohorts[c], distributions[d], batches[b]); return 15;
        }
        ++checked;
        printf("sample cohort=%s distribution=%s batch=%u style=%s dispatch=%s trial=%u position=%u cycles_base=%ld cycles=%ld ticks_base=%ld ticks=%ld enabled=%ld running=%ld base_enabled=%ld base_running=%ld sum=%lu expected=%lu observed=%lu expected_observed=%lu inputs_unchanged=1 length_unchanged=1\n",
               cohorts[c], distributions[d], batches[b], bodyStyles[k/3], dispatches[k%3], t, j,
               baseline.cycles, sample.cycles, baseline.ticks, sample.ticks, sample.enabled, sample.running,
               baseline.enabled, baseline.running, output.result, expected[d][b].result, output.observed, expected[d][b].observed);
      }
    }
  }
  close(perf);
  for (auto *object : objects) bpf_object__close(object);
  std::string summary = "{\"rc\":0,\"stage\":\"bpf-dispatch-batch-size\",\"correct_batches\":" + std::to_string(checked) + ",\"native_batches\":" + std::to_string(nativeChecked) + "}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
