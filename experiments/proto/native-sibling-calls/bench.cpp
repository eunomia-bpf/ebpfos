#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <x86intrin.h>

#define DECLARE(N) extern "C" int tail_##N(unsigned char); \
                  extern "C" int call_##N(unsigned char);
DECLARE(direct) DECLARE(n2) DECLARE(n8) DECLARE(n64)
constexpr unsigned iterations = 4096, trials = 101;
static volatile long sink;
static uint64_t counter(int fd) {
  uint64_t value;
  if (read(fd, &value, sizeof(value)) != sizeof(value)) {
    perror("perf read"); exit(3);
  }
  return value;
}
static uint64_t start() { _mm_lfence(); return __rdtsc(); }
static uint64_t stop() {
  unsigned aux; auto value = __rdtscp(&aux); _mm_lfence(); return value;
}
template<int (*Work)(unsigned char)>
__attribute__((noinline)) static long batch() {
  long sum = 0;
  for (unsigned i = 0; i < iterations; ++i) sum += Work((unsigned char)i);
  return sum;
}
struct Sample { int64_t cycles, ticks; };
static Sample measure(int fd, long (*work)()) {
  auto c = counter(fd), s = start();
  if (work) sink = work();
  auto ticks = stop() - s, cycles = counter(fd) - c;
  return {int64_t(cycles), int64_t(ticks)};
}
template<typename T> static T median(std::array<T, trials> values) {
  std::sort(values.begin(), values.end()); return values[trials / 2];
}
template<int (*Tail)(unsigned char), int (*Call)(unsigned char)>
static bool run(int fd, const char *name, unsigned targets) {
  long expected = 0;
  for (unsigned i = 0; i < 256; ++i) {
    int value = i ^ (targets ? ((i & (targets - 1)) + 1) : 1);
    if (Tail(i) != value || Call(i) != value) return false;
    expected += value * (iterations / 256);
  }
  for (unsigned i = 0; i < 32; ++i) { sink = batch<Tail>(); sink = batch<Call>(); }
  std::array<int64_t, trials> empty, tail, call, delta, tickDelta;
  for (unsigned i = 0; i < trials; ++i) {
    auto e = measure(fd, nullptr); Sample t, c;
    if (i & 1) { c = measure(fd, batch<Call>); if (sink != expected) return false;
                 t = measure(fd, batch<Tail>); }
    else { t = measure(fd, batch<Tail>); if (sink != expected) return false;
           c = measure(fd, batch<Call>); }
    if (sink != expected) return false;
    empty[i] = e.cycles; tail[i] = t.cycles; call[i] = c.cycles;
    delta[i] = c.cycles - t.cycles; tickDelta[i] = c.ticks - t.ticks;
    printf("sample name=%s trial=%u order=%s cycles_empty=%ld cycles_tail=%ld cycles_call=%ld ticks_empty=%ld ticks_tail=%ld ticks_call=%ld\n",
           name, i, i & 1 ? "call-first" : "tail-first", e.cycles, t.cycles,
           c.cycles, e.ticks, t.ticks, c.ticks);
  }
  printf("result name=%s native_tail_cycles=%.6f native_call_cycles=%.6f paired_extra_cycles=%.6f paired_extra_ticks=%.6f empty_cycles=%ld sum=%ld samples=%u iterations=%u\n",
         name, double(median(tail) - median(empty)) / iterations,
         double(median(call) - median(empty)) / iterations,
         double(median(delta)) / iterations, double(median(tickDelta)) / iterations,
         median(empty), expected, trials, iterations);
  return true;
}
int main() {
  perf_event_attr attr = {};
  attr.size = sizeof(attr); attr.type = PERF_TYPE_HARDWARE;
  attr.config = PERF_COUNT_HW_CPU_CYCLES; attr.exclude_hv = 1;
  int fd = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
  if (fd < 0) { perror("perf_event_open"); return 2; }
  bool ok = run<tail_direct, call_direct>(fd, "direct", 0) &&
            run<tail_n2, call_n2>(fd, "indirect-2", 2) &&
            run<tail_n8, call_n8>(fd, "indirect-8", 8) &&
            run<tail_n64, call_n64>(fd, "indirect-64", 64);
  close(fd); printf("correct=%d\n", ok); return ok ? 0 : 4;
}
