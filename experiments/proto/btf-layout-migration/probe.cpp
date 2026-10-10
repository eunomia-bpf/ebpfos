#include "migration.h"
#include "layouts.h"
#include <atomic>
#include <chrono>
#include <cstdio>
#include <mutex>
#include <shared_mutex>
#include <thread>

static uint64_t now() {
 return std::chrono::duration_cast<std::chrono::nanoseconds>(
  std::chrono::steady_clock::now().time_since_epoch()).count();
}
int main() {
 try {
  Migration plan;
  constexpr size_t n = 100000;
  std::vector<old_layout> old(n);
  std::vector<new_layout> next(n);
  if (plan.old_size != sizeof(old_layout) || plan.new_size != sizeof(new_layout))
   throw std::runtime_error("native/BTF layout mismatch");
  for (size_t i = 0; i < n; ++i) old[i] = {i*7, unsigned(i), -int(i), unsigned(i)^0xa5a5, i*13};
  for (const auto &m : plan.moves)
   std::printf("PX1_FIELD name=%s from=%zu to=%zu bytes=%zu->%zu signed=%u\n",
               m.name.c_str(), m.from, m.to, m.old_size, m.new_size, m.sign);
  std::shared_mutex gate;
  bool published = false;
  std::atomic<bool> stop{false};
  std::atomic<uint64_t> updates{0};
  std::vector<std::thread> workers;
  for (size_t t = 0; t < 4; ++t) workers.emplace_back([&,t] {
   size_t i = t;
   while (!stop.load()) {
    { std::shared_lock lock(gate);
      if (published) ++next[i].count; else ++old[i].count;
    }
    ++updates;
    i += 4; if (i >= n) i = t;
   }
  });
  std::this_thread::sleep_for(std::chrono::milliseconds(30));
  const auto request = now();
  std::unique_lock lock(gate);
  const auto start = now();
  for (size_t i = 0; i < n; ++i) plan.apply(&old[i], &next[i]);
  const auto migrated = now();
  size_t bad = 0;
  for (size_t i = 0; i < n; ++i)
   bad += next[i].id != old[i].id || next[i].count != old[i].count ||
          next[i].flags != old[i].flags || next[i].balance != old[i].balance || next[i].added != 0;
  published = true;
  const auto end = now();
  lock.unlock();
  std::this_thread::sleep_for(std::chrono::milliseconds(30));
  stop = true;
  for (auto &w : workers) w.join();
  std::printf("PX1_RESULT objects=%zu retained_fields=%zu old_size=%zu new_size=%zu updates=%llu acquire_ns=%llu migrate_ns=%llu pause_ns=%llu bad=%zu\n",
              n, plan.moves.size(), sizeof(old_layout), sizeof(new_layout),
              (unsigned long long)updates.load(), (unsigned long long)(start-request),
              (unsigned long long)(migrated-start), (unsigned long long)(end-start), bad);
  return bad ? 1 : 0;
 } catch (const std::exception &e) { std::printf("PX1_ERROR %s\n", e.what()); return 1; }
}
