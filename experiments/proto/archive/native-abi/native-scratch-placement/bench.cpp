#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <x86intrin.h>

using Work = unsigned long (*)(unsigned long, unsigned char *);
extern "C" unsigned long scratch_ne(unsigned long, unsigned char *);
extern "C" unsigned long scratch_exit(unsigned long, unsigned char *);
constexpr unsigned iterations = 4096, trials = 101;
constexpr std::array<unsigned, 8> offsets = {0, 1, 7, 8, 15, 16, 56, 63};
static const std::array<Work, 2> variants = {scratch_ne, scratch_exit};
alignas(4096) static unsigned char storage[8192];
static volatile unsigned long sink;
static unsigned long oracle(unsigned long x) {
  unsigned long sum = 0;
  for (unsigned i = 0; i < 16; ++i) sum = (sum * 33) ^ (x + i * 13);
  return sum;
}
__attribute__((noinline)) static unsigned long batch(Work work, unsigned char *end) {
  unsigned long sum = 0;
  for (unsigned i = 0; i < iterations; ++i) sum += work(255, end);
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
static Sample measure(int fd, Work work, unsigned char *end) {
  auto c = counter(fd); _mm_lfence(); auto s = __rdtsc();
  if (work) sink = batch(work, end);
  unsigned aux; auto stop = __rdtscp(&aux); _mm_lfence();
  auto cycles = counter(fd) - c;
  return {int64_t(cycles), int64_t(stop - s)};
}
int main() {
  perf_event_attr attr = {}; attr.size = sizeof(attr);
  attr.type = PERF_TYPE_HARDWARE; attr.config = PERF_COUNT_HW_CPU_CYCLES;
  attr.exclude_hv = 1;
  int fd = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
  if (fd < 0) { perror("perf_event_open"); return 2; }
  unsigned checked = 0, batches = 0;
  for (unsigned cohort = 0; cohort < 2; ++cohort) {
    unsigned origin = cohort ? 4096 - 128 : 1024;
    for (unsigned offset : offsets) {
      auto *base = storage + origin + offset;
      unsigned lineSplits = 0, pageSplits = 0;
      for (unsigned i = 0; i < 16; ++i) {
        auto address = uintptr_t(base + i * 8);
        lineSplits += address / 64 != (address + 7) / 64;
        pageSplits += address / 4096 != (address + 7) / 4096;
      }
      printf("placement cohort=%s offset=%u address=%lu mod64=%lu mod4096=%lu line_split_words=%u page_split_words=%u\n",
             cohort ? "boundary" : "inside", offset, uintptr_t(base),
             uintptr_t(base) % 64, uintptr_t(base) % 4096, lineSplits, pageSplits);
      for (auto work : variants) for (unsigned i = 0; i < 1024; ++i) {
        unsigned long x = i < 256 ? i : (0x9e3779b97f4a7c15UL * i) ^ ~0UL;
        base[-1] = base[128] = 0xa5;
        if (work(x, base + 128) != oracle(x) || base[-1] != 0xa5 || base[128] != 0xa5)
          return 4;
        for (unsigned j = 0; j < 16; ++j) {
          unsigned long word;
          // Byte-safe oracle for intentionally unaligned native word accesses.
          memcpy(&word, base + j * 8, sizeof(word));
          if (word != x + j * 13) return 5;
        }
        ++checked;
      }
    }
  }
  const unsigned long expected = oracle(255) * iterations;
  for (unsigned t = 0; t < trials; ++t) for (unsigned step = 0; step < 32; ++step) {
    unsigned cell = (step + t) % 32, cohort = cell / 16, form = (cell / 8) % 2;
    unsigned offset = offsets[cell % 8], origin = cohort ? 4096 - 128 : 1024;
    auto empty = measure(fd, nullptr, nullptr);
    for (unsigned j = 0; j < 2; ++j) {
      unsigned shifted = (t + cell + j) % 2;
      auto *end = storage + origin + (shifted ? offset : 0) + 128;
      for (unsigned warm = 0; warm < 2; ++warm) sink = batch(variants[form], end);
      auto sample = measure(fd, variants[form], end);
      if (sink != expected) {
        printf("mismatch cohort=%u offset=%u form=%u got=%lu expected=%lu\n",
               cohort, offset, form, sink, expected); return 6;
      }
      ++batches;
      printf("sample cohort=%s offset=%u form=%s trial=%u position=%u cell_position=%u kind=%s cycles_empty=%ld cycles_entry=%ld ticks_empty=%ld ticks_entry=%ld sum=%lu\n",
             cohort ? "boundary" : "inside", offset, form ? "exit" : "ne", t, j,
             step, shifted ? "shifted" : "baseline", empty.cycles, sample.cycles,
             empty.ticks, sample.ticks, sink);
    }
  }
  close(fd);
  printf("correct=1 checked_inputs=%u correct_batches=%u iterations=%u trials=%u\n",
         checked, batches, iterations, trials);
  return 0;
}
