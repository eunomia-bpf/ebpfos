#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <x86intrin.h>
using Work = unsigned long (*)(unsigned long, unsigned char *);
extern "C" unsigned long scratch_ne(unsigned long, unsigned char *);
extern "C" unsigned long history_call(unsigned long, unsigned char *, Work);
#include "targets.h"
using Batch = unsigned long (*)(unsigned long, unsigned char *);
extern "C" unsigned long measured_direct(unsigned long, unsigned char *);
extern "C" unsigned long measured_indirect(unsigned long, unsigned char *);
static const std::array<Batch, 2> batches = {measured_direct, measured_indirect};
alignas(4096) static unsigned char storage[4096];
static unsigned char *const end = storage + 1024 + 128;
static volatile unsigned long sink;
constexpr unsigned trials = 101, history_calls = 256;
constexpr unsigned measured_calls = 16;
constexpr std::array<unsigned, 5> recoveries = {0, 1, 2, 16, 256};
constexpr std::array<unsigned, 4> counts = {0, 1, 8, 64};
static unsigned long oracle(unsigned long x) {
  unsigned long sum = 0;
  for (unsigned i = 0; i < 16; ++i) sum = (sum * 33) ^ (x + i * 13);
  return sum;
}
__attribute__((noinline)) static unsigned long history_batch(unsigned n, unsigned target_count) {
  unsigned long sum = 0;
  for (unsigned i = 0; i < n; ++i) {
    // Power-of-two target sets. Both phases reach the same assembly jump.
    auto work = target_count ? targets[i & (target_count - 1)] : scratch_ne;
    sum += history_call(255, end, work);
  }
  return sum;
}
static uint64_t measure(Batch work) {
  _mm_lfence(); auto start = __rdtsc();
  sink = work(measured_calls, end);
  unsigned aux; auto stop = __rdtscp(&aux); _mm_lfence();
  return stop - start;
}
int main() {
  printf("placement scratch=%lu mod64=%lu mod4096=%lu history_calls=%u\n",
         uintptr_t(end - 128), uintptr_t(end - 128) % 64,
         uintptr_t(end - 128) % 4096, history_calls);
  unsigned checked = 0, timed_batches = 0, histories = 0, recovery_batches = 0;
  for (unsigned target = 0; target < 65; ++target) {
    Work work = target ? targets[target - 1] : scratch_ne;
    printf("target index=%u address=%lu\n", target, uintptr_t(work));
    for (unsigned i = 0; i < 1024; ++i) {
      unsigned long x = i < 256 ? i : (0x9e3779b97f4a7c15UL * i) ^ ~0UL;
      end[-129] = end[0] = 0xa5;
      if (history_call(x, end, work) != oracle(x) || end[-129] != 0xa5 || end[0] != 0xa5) return 2;
      for (unsigned j = 0; j < 16; ++j) {
        unsigned long value; memcpy(&value, end - 128 + j * 8, 8);
        if (value != x + j * 13) return 3;
      }
      ++checked;
    }
  }
  for (unsigned t = 0; t < trials; ++t) for (unsigned step = 0; step < 40; ++step) {
    unsigned cell = (step + t) % 40, mode = cell / 20;
    unsigned recovery = recoveries[(cell % 20) / 4], count = counts[cell % 4];
    auto work = batches[mode];
    for (unsigned j = 0; j < 2; ++j) {
      bool changed = (t + cell + j) % 2;
      auto warm = work(history_calls, end);
      auto history = history_batch(history_calls, changed ? count : 0);
      auto recovered = work(recovery, end);
      auto ticks = measure(work);
      if (warm != oracle(255) * history_calls || history != warm) return 4;
      ++histories;
      if (recovered != oracle(255) * recovery) return 6;
      ++recovery_batches;
      if (sink != oracle(255) * measured_calls) return 5;
      ++timed_batches;
      printf("sample mode=%s recovery=%u targets=%u trial=%u position=%u cell_position=%u kind=%s ticks=%lu sum=%lu\n",
             mode ? "indirect" : "direct", recovery, count, t, j, step, changed ? "changed" : "self", ticks, sink);
    }
  }
  printf("correct=1 checked_inputs=%u correct_histories=%u correct_batches=%u correct_recovery_batches=%u measured_calls=%u trials=%u\n",
         checked, histories, timed_batches, recovery_batches, measured_calls, trials);
}
