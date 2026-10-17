#include "../../native-abi/btf-layout-migration/migration.h"
#include "../../native-abi/btf-layout-migration/layouts.h"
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
__attribute__((noinline)) static void old_update(old_layout &o) { ++o.count; }
struct InjectedFailure {};
int main() {
 try {
  Migration plan;
  constexpr size_t n = 100000;
  std::vector<old_layout> old(n), before(n), unsafe(n);
  if (plan.old_size != sizeof(old_layout) || plan.new_size != sizeof(new_layout))
   throw std::runtime_error("native/BTF size mismatch");
  for (size_t i = 0; i < n; ++i) old[i] = {i*7, unsigned(i), -int(i), unsigned(i)^0xa5a5, i*13};
  std::shared_mutex gate;
  void (*entry)(old_layout &) = old_update;
  std::atomic<bool> stop{false};
  std::atomic<uint64_t> calls{0};
  std::vector<std::thread> workers;
  for (size_t t = 0; t < 4; ++t) workers.emplace_back([&,t] {
   size_t i = t;
   while (!stop.load()) {
    { std::shared_lock lock(gate); entry(old[i]); ++calls; }
    i += 4; if (i >= n) i = t;
   }
  });
  std::this_thread::sleep_for(std::chrono::milliseconds(20));
  size_t total_bad = 0;
  const uint64_t calls_before = calls.load();
  for (size_t fail_at : {size_t(0), size_t(1), n/3, n-1}) {
   std::vector<new_layout> staged(n);
   const auto request = now();
   std::unique_lock lock(gate);
   const auto acquired = now();
   std::memcpy(before.data(), old.data(), n*sizeof(old_layout));
   size_t completed = 0;
   bool failed = false;
   try {
    for (size_t i = 0; i < n; ++i) {
     if (i == fail_at) throw InjectedFailure{};
     plan.apply(&old[i], &staged[i]);
     ++completed;
    }
   } catch (const InjectedFailure &) { failed = true; }
   size_t bad = 0;
   for (size_t i = 0; i < n; ++i)
    bad += std::memcmp(&before[i], &old[i], sizeof(old_layout)) != 0;
   const bool binding_kept = entry == old_update;
   total_bad += bad + !failed + !binding_kept;
   const auto checked = now();
   lock.unlock();
   std::printf("PX1_ROLLBACK fail_at=%zu staged=%zu acquire_ns=%llu pause_ns=%llu changed_old_objects=%zu old_binding=%u\n",
    fail_at, completed, (unsigned long long)(acquired-request),
    (unsigned long long)(checked-acquired), bad, binding_kept);
   std::this_thread::sleep_for(std::chrono::milliseconds(10));
  }
  stop = true;
  for (auto &w : workers) w.join();
  /* Negative control: overwrite old storage before the epoch commits. */
  std::memcpy(unsafe.data(), old.data(), n*sizeof(old_layout));
  new_layout tmp{};
  for (size_t i = 0; i < n/3; ++i) {
   plan.apply(&old[i], &tmp);
   std::memcpy(&unsafe[i], &tmp, sizeof(tmp));
  }
  size_t corrupt = 0;
  for (size_t i = 0; i < n; ++i)
   corrupt += std::memcmp(&unsafe[i], &old[i], sizeof(old_layout)) != 0;
  std::printf("PX1_RESULT failures=4 bad=%zu old_calls_after=%llu inplace_changed_objects=%zu shadow_bytes=%zu\n",
   total_bad, (unsigned long long)(calls.load()-calls_before), corrupt, n*sizeof(new_layout));
  return total_bad || !corrupt || calls.load() == calls_before ? 1 : 0;
 } catch (const std::exception &e) { std::printf("PX1_ERROR %s\n", e.what()); return 1; }
}
