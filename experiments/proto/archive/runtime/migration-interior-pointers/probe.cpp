#include "../../native-abi/btf-layout-migration/migration.h"
#include "../../native-abi/btf-layout-migration/layouts.h"
#include <chrono>
#include <cstdio>

static uint64_t now() {
 return std::chrono::duration_cast<std::chrono::nanoseconds>(
  std::chrono::steady_clock::now().time_since_epoch()).count();
}
static void *translate(void *pointer, const Migration &plan,
                       const std::vector<old_layout> &old, std::vector<new_layout> &next) {
 const auto begin = reinterpret_cast<uintptr_t>(old.data());
 const auto p = reinterpret_cast<uintptr_t>(pointer);
 if (p < begin || p >= begin+old.size()*plan.old_size)
  throw std::runtime_error("pointer outside registered objects");
 const auto index = (p-begin)/plan.old_size, offset = (p-begin)%plan.old_size;
 for (const auto &m : plan.moves) if (m.from == offset) {
  if (m.old_size != m.new_size) throw std::runtime_error("alias pointee width changed");
  return reinterpret_cast<char *>(next.data())+index*plan.new_size+m.to;
 }
 throw std::runtime_error("alias field removed");
}
int main() {
 try {
  Migration plan;
  constexpr size_t n = 100000;
  std::vector<old_layout> old(n);
  std::vector<new_layout> next(n);
  std::vector<void *> aliases(n), staged;
  if (plan.old_size != sizeof(old_layout) || plan.new_size != sizeof(new_layout))
   throw std::runtime_error("native/BTF size mismatch");
  for (size_t i = 0; i < n; ++i) {
   old[i] = {i*7, unsigned(i), -int(i), unsigned(i)^0xa5a5, i*13};
   aliases[i] = &old[i].count;
  }
  const auto migration_start = now();
  for (size_t i = 0; i < n; ++i) plan.apply(&old[i], &next[i]);
  const auto migration_end = now();
  /* Keep old storage allocated so the stale writes are observable safely. */
  for (auto p : aliases) ++*static_cast<unsigned long long *>(p);
  size_t stale = 0;
  for (size_t i = 0; i < n; ++i) stale += next[i].count != old[i].count;
  std::printf("PX1_CONTROL retained_aliases=%zu stale_destination_objects=%zu\n", n, stale);
  for (size_t i = 0; i < n; ++i) { old[i].count = i*7; plan.apply(&old[i], &next[i]); }
  const auto remap_start = now();
  staged.reserve(n);
  for (auto p : aliases) staged.push_back(translate(p, plan, old, next));
  const auto remap_end = now();
  aliases.swap(staged);
  for (auto p : aliases) ++*static_cast<unsigned long long *>(p);
  size_t bad = 0;
  for (size_t i = 0; i < n; ++i)
   bad += next[i].count != i*7+1 || old[i].count != i*7 ||
          next[i].id != old[i].id || next[i].flags != old[i].flags ||
          next[i].balance != old[i].balance || next[i].added != 0;
  /* Preflight must reject these, rather than retaining an invalid pointer. */
  unsigned int rejected = 0;
  for (void *p : {static_cast<void *>(&old[0].removed), static_cast<void *>(&old[0].flags)}) {
   try { (void)translate(p, plan, old, next); }
   catch (const std::runtime_error &e) {
    ++rejected;
    std::printf("PX1_REJECT reason=%s\n", e.what());
   }
  }
  /* Full preflight: a final invalid alias must leave all published slots unchanged. */
  auto before = aliases;
  std::vector<void *> pending;
  bool failed = false;
  try {
   for (size_t i = 0; i < n; ++i) pending.push_back(translate(&old[i].count, plan, old, next));
   pending.push_back(translate(&old[0].removed, plan, old, next));
   aliases.swap(pending);
  } catch (const std::runtime_error &) { failed = true; }
  const bool intact = aliases == before;
  std::printf("PX1_RESULT objects=%zu scalar_migrate_ns=%llu alias_remap_ns=%llu stale_control=%zu bad=%zu unsupported_rejected=%u failed_preflight=%u aliases_intact=%u\n",
   n, (unsigned long long)(migration_end-migration_start), (unsigned long long)(remap_end-remap_start),
   stale, bad, rejected, failed, intact);
  return stale != n || bad || rejected != 2 || !failed || !intact ? 1 : 0;
 } catch (const std::exception &e) { std::printf("PX1_ERROR %s\n", e.what()); return 1; }
}
