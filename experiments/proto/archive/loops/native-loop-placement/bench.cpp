#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <x86intrin.h>

using Work = unsigned long (*)(unsigned long);
#define DECLARE(P) extern "C" unsigned long ne_p##P(unsigned long); \
                  extern "C" unsigned long exit_p##P(unsigned long);
DECLARE(0) DECLARE(4) DECLARE(8) DECLARE(12)
DECLARE(16) DECLARE(20) DECLARE(24) DECLARE(28)
DECLARE(32) DECLARE(36) DECLARE(40) DECLARE(44)
DECLARE(48) DECLARE(52) DECLARE(56) DECLARE(60)
#define PAIR(P) std::array<Work, 2>{ne_p##P, exit_p##P}
static const std::array<std::array<Work, 2>, 16> variants = {
    PAIR(0), PAIR(4), PAIR(8), PAIR(12), PAIR(16), PAIR(20), PAIR(24), PAIR(28),
    PAIR(32), PAIR(36), PAIR(40), PAIR(44), PAIR(48), PAIR(52), PAIR(56), PAIR(60)};
constexpr unsigned iterations = 4096, trials = 101;
static volatile unsigned long sink;
static unsigned long oracle(unsigned long x) {
  unsigned long sum = 0;
  for (unsigned i = 0; i < 16; ++i) sum = (sum * 33) ^ (x + i * 13);
  return sum;
}
__attribute__((noinline)) static unsigned long batch(Work work) {
  unsigned long sum = 0;
  for (unsigned i = 0; i < iterations; ++i) sum += work(255);
  return sum;
}
static uint64_t counter(int fd) {
  uint64_t value;
  if (read(fd, &value, sizeof(value)) != sizeof(value)) {
    perror("perf read"); exit(3);
  }
  return value;
}
struct Sample { int64_t cycles, ticks; };
static Sample measure(int fd, Work work) {
  auto c = counter(fd); _mm_lfence(); auto s = __rdtsc();
  if (work) sink = batch(work);
  unsigned aux; auto end = __rdtscp(&aux); _mm_lfence();
  auto cycles = counter(fd) - c;
  return {int64_t(cycles), int64_t(end - s)};
}
int main() {
  perf_event_attr attr = {}; attr.size = sizeof(attr);
  attr.type = PERF_TYPE_HARDWARE; attr.config = PERF_COUNT_HW_CPU_CYCLES;
  attr.exclude_hv = 1;
  int fd = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
  if (fd < 0) { perror("perf_event_open"); return 2; }
  unsigned checked = 0;
  for (const auto &pair : variants) for (auto work : pair) {
    for (unsigned i = 0; i < 1024; ++i) {
      // Include low/high bits and unsigned wraparound outside timing.
      unsigned long x = i < 256 ? i : (0x9e3779b97f4a7c15UL * i) ^ ~0UL;
      if (work(x) != oracle(x)) return 4;
      ++checked;
    }
    sink = batch(work);
  }
  const unsigned long expected = oracle(255) * iterations;
  unsigned batches = 0;
  for (unsigned t = 0; t < trials; ++t) for (unsigned step = 0; step < 16; ++step) {
    unsigned phase = (t + step) % 16;
    auto empty = measure(fd, nullptr);
    for (unsigned j = 0; j < 2; ++j) {
      unsigned form = (t + phase + j) % 2;
      auto sample = measure(fd, variants[phase][form]);
      if (sink != expected) {
        printf("mismatch phase=%u form=%u got=%lu expected=%lu\n",
               phase * 4, form, sink, expected); return 5;
      }
      ++batches;
      printf("sample phase=%u form=%s trial=%u position=%u phase_position=%u cycles_empty=%ld cycles_entry=%ld ticks_empty=%ld ticks_entry=%ld sum=%lu\n",
             phase * 4, form ? "exit" : "ne", t, j, step, empty.cycles,
             sample.cycles, empty.ticks, sample.ticks, sink);
    }
  }
  close(fd);
  printf("correct=1 checked_inputs=%u correct_batches=%u iterations=%u trials=%u\n",
         checked, batches, iterations, trials);
  return 0;
}
