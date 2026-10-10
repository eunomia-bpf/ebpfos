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
int tree_inline_entry(void *), tree_shared_entry(void *);
int guard_inline_entry(void *), guard_shared_entry(void *);
int hint_inline_entry(void *), hint_shared_entry(void *);
#define DECLARE(p) unsigned long inline_rec##p(unsigned long, unsigned long); \
                   unsigned long shared_rec##p(unsigned long, unsigned long);
CALLER_CASES(DECLARE)
#undef DECLARE
unsigned long shared_group8(unsigned long);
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
static Sample measure(int perf, Native native) {
  unsigned long ctx[2] = {0, 39};
  auto c = counter(perf); auto s = start();
  native(ctx);
  auto ticks = stop() - s; auto after = counter(perf);
  return {int64_t(after.cycles-c.cycles), int64_t(ticks),
          int64_t(after.enabled-c.enabled), int64_t(after.running-c.running)};
}
static Data input(unsigned cohort, unsigned distribution) {
  Data value = {}; value.observed = ~0UL;
  for (unsigned i = 0; i < INPUTS; ++i) {
    unsigned source = i;
    value.inputs[i].count = cohort == 0 ? 0 : 112;
    unsigned target = source < 228 ? 0 : 1 + (source - 228) / 4;
    if (distribution == 1) target = target == 0 ? 7 : target == 7 ? 0 : target;
    value.inputs[i].selector = target;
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
  // argv[1] is this native fixture's ELF carrier for the existing KVM transport.
  if (argc != 3) return 2;
  std::string prefix = argv[2];
  const std::array<std::array<Native, 2>, 3> native = {{{tree_inline_entry, tree_shared_entry},
                                                     {guard_inline_entry, guard_shared_entry},
                                                     {hint_inline_entry, hint_shared_entry}}};
  constexpr std::array<const char *, 2> styles = {"inline", "shared"};
  constexpr std::array<const char *, 3> dispatches = {"tree", "guard", "hint"};
  constexpr std::array<const char *, 2> orders = {"replayed", "fresh"};
  constexpr std::array<const char *, 2> distributions = {"hot0", "hot7"};
  printf("address name=tree_inline_entry value=%lu\n", uintptr_t(tree_inline_entry));
  printf("address name=tree_shared_entry value=%lu\n", uintptr_t(tree_shared_entry));
  printf("address name=guard_inline_entry value=%lu\n", uintptr_t(guard_inline_entry));
  printf("address name=guard_shared_entry value=%lu\n", uintptr_t(guard_shared_entry));
  printf("address name=hint_inline_entry value=%lu\n", uintptr_t(hint_inline_entry));
  printf("address name=hint_shared_entry value=%lu\n", uintptr_t(hint_shared_entry));
#define ADDRESS(p) printf("address name=inline_rec" #p " value=%lu\n", uintptr_t(inline_rec##p)); \
                   printf("address name=shared_rec" #p " value=%lu\n", uintptr_t(shared_rec##p));
  CALLER_CASES(ADDRESS)
#undef ADDRESS
  printf("address name=shared_group8 value=%lu\n", uintptr_t(shared_group8));
  constexpr char noVerifier[] = "native-only: no BPF verifier invoked\n";
  writeFile(prefix + ".verifier", noVerifier, sizeof(noVerifier) - 1);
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
  unsigned checked = 0;
  for (unsigned cohort = 0; cohort < cohorts.size(); ++cohort) {
    std::array<Data, 2> source = {input(cohort, 0), input(cohort, 1)};
    for (unsigned distribution = 0; distribution < 2; ++distribution)
    for (unsigned i = 0; i < INPUTS; ++i) {
      auto in = source[distribution].inputs[i];
      printf("input cohort=%s distribution=%s source_index=%u count=%lu seed=%lu selector=%lu\n",
             cohorts[cohort], distributions[distribution], i, in.count, in.seed, in.selector);
    }
    for (unsigned t = 0; t < trials; ++t) {
      std::mt19937_64 random(0x72616e646f6d0301ULL + cohort * trials + t);
      std::array<std::array<Data, 5>, 2> shuffled;
      for (unsigned phase = 0; phase < 5; ++phase) {
        auto indices = shuffle(random);
        for (unsigned distribution = 0; distribution < 2; ++distribution)
          shuffled[distribution][phase] = permute(source[distribution], indices);
        printPermutation(cohorts[cohort], t, phase, indices);
      }
      std::array<Data, 2> expected = {oracle(shuffled[0][4]), oracle(shuffled[1][4])};
      auto baseline = measure(perf, empty_native);
      for (unsigned j = 0; j < 24; ++j) {
        unsigned which = (j + t) % 24, k = which % 2, dispatch = (which / 2) % 3,
                 order = (which / 6) % 2, distribution = which / 12;
        auto run = native[dispatch][k];
        auto install = [&](const Data &value) {
          memcpy(const_cast<Data *>(&native_data), &value, sizeof(value));
        };
        unsigned long ctx[2] = {0, 39};
        for (unsigned warm = 0; warm < 4; ++warm) {
          install(order == 1 ? shuffled[distribution][warm] : shuffled[distribution][4]);
          run(ctx);
        }
        install(shuffled[distribution][4]);
        auto sample = measure(perf, run);
        Data output;
        memcpy(&output, const_cast<const Data *>(&native_data), sizeof(output));
        if (memcmp(output.inputs, shuffled[distribution][4].inputs, sizeof(output.inputs)) ||
            output.result != expected[distribution].result || output.observed != expected[distribution].observed) {
          printf("mismatch cohort=%s distribution=%s order=%s dispatch=%s style=%s sum=%lu expected=%lu observed=%lu expected_observed=%lu\n",
                 cohorts[cohort], distributions[distribution], orders[order], dispatches[dispatch], styles[k], output.result,
                 expected[distribution].result, output.observed, expected[distribution].observed); return 15;
        }
        ++checked;
        printf("sample cohort=%s distribution=%s order=%s trial=%u position=%u dispatch=%s style=%s iterations=%u cycles_base=%ld cycles=%ld ticks_base=%ld ticks=%ld enabled=%ld running=%ld sum=%lu expected=%lu observed=%lu expected_observed=%lu\n",
               cohorts[cohort], distributions[distribution], orders[order], t, j, dispatches[dispatch], styles[k], ITERATIONS,
               baseline.cycles, sample.cycles, baseline.ticks, sample.ticks, sample.enabled,
               sample.running, output.result, expected[distribution].result, output.observed, expected[distribution].observed);
      }
    }
  }
  close(perf);
  printf("execution kind=native rc=0 bpf_loads=0 correct_batches=%u\n", checked);
  std::string summary = "{\"rc\":0,\"stage\":\"native-dispatch-boolean-hint\",\"bpf_loads\":0,\"correct_batches\":" + std::to_string(checked) + "}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
