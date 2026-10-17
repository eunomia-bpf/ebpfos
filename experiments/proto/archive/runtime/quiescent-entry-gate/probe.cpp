#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <mutex>
#include <thread>
#include <vector>

static uint64_t now() {
 return std::chrono::duration_cast<std::chrono::nanoseconds>(
  std::chrono::steady_clock::now().time_since_epoch()).count();
}
class Gate {
 std::mutex mutex;
 std::condition_variable changed;
 bool closed = false;
 size_t active = 0;
public:
 uint64_t blocked = 0;
 bool enter(const std::atomic<bool> &stop) {
  std::unique_lock lock(mutex);
  if (closed) ++blocked;
  changed.wait(lock, [&] { return !closed || stop.load(); });
  if (stop.load()) return false;
  ++active;
  return true;
 }
 void leave() {
  std::lock_guard lock(mutex);
  if (!--active) changed.notify_all();
 }
 size_t close() {
  std::unique_lock lock(mutex);
  closed = true;
  const size_t existing = active;
  changed.wait(lock, [&] { return active == 0; });
  return existing;
 }
 void open() {
  std::lock_guard lock(mutex);
  closed = false;
  changed.notify_all();
 }
};
int main() {
 Gate gate;
 std::atomic<bool> stop{false}, sleep_next{false}, sleeper_entered{false};
 std::atomic<uint64_t> generation{0}, batches{0}, mixed{0}, sink{0};
 std::vector<std::thread> workers;
 for (size_t t = 0; t < 4; ++t) workers.emplace_back([&,t] {
  uint64_t x = t+1;
  while (gate.enter(stop)) {
   const auto saved = generation.load();
   if (t == 0 && sleep_next.exchange(false)) {
    sleeper_entered = true;
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
   }
   for (size_t i = 0; i < 1024; ++i) x = x*1664525+1013904223;
   sink.store(x);
   if (saved != generation.load()) ++mixed;
   ++batches;
   gate.leave();
  }
 });
 std::this_thread::sleep_for(std::chrono::milliseconds(20));
 for (unsigned int i = 0; i < 16; ++i) {
  const auto request = now();
  const auto active = gate.close();
  const auto drained = now();
  const auto before = batches.load();
  std::this_thread::sleep_for(std::chrono::milliseconds(1));
  const auto crossed = batches.load()-before;
  mixed += crossed;
  ++generation;
  gate.open();
  std::printf("PX1_GATE index=%u existing=%zu drain_ns=%llu calls_while_closed=%llu\n",
   i, active, (unsigned long long)(drained-request), (unsigned long long)crossed);
  std::this_thread::sleep_for(std::chrono::milliseconds(2));
 }
 sleep_next = true;
 const auto deadline = now()+2000000000;
 while (!sleeper_entered.load() && now() < deadline) std::this_thread::yield();
 const bool observed_sleeper = sleeper_entered.load();
 const auto request = now();
 const auto active = gate.close();
 const auto delay = now()-request;
 ++generation;
 gate.open();
 stop = true;
 gate.open();
 for (auto &w : workers) w.join();
 std::printf("PX1_RESULT batches=%llu mixed=%llu blocked_entries=%llu sleeper_observed=%u sleeper_active=%zu sleeper_drain_ns=%llu\n",
  (unsigned long long)batches.load(), (unsigned long long)mixed.load(),
  (unsigned long long)gate.blocked, observed_sleeper, active, (unsigned long long)delay);
 return mixed.load() || !observed_sleeper ? 1 : 0;
}
