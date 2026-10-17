// SPDX-License-Identifier: GPL-2.0-only
// Exercise the real cold L1 journal with one eight-shape diagnostic family.
#define main rt_ondemand_main
#include "../rt-live/ondemand_switch.cpp"
#undef main
#include <atomic>
#include <thread>
#include <sys/ioctl.h>
#include <fcntl.h>

static unsigned long long oracle(unsigned n, const unsigned long long *a)
{
 switch (n) {
 case 0:return 17;
 case 1:return a[0] ^ 33;
 case 2:return a[0] + a[1] * 3;
 case 3:return (a[0] ^ a[1]) + a[2] * 7;
 case 4:return (a[0] * 9 + a[1]) ^ (a[2] + a[3] * 11);
 case 5:return ((a[0] + a[1]) ^ (a[2] * 13 + a[3])) + a[4];
 case 6:return (long long)(int)a[0] * 23 - (int)a[1];
 case 7:return a[0] < a[1];
 default:return a[0] * 29;
 }
}
static bool samples(int fd, unsigned delta, unsigned long long &count)
{
 unsigned long long random = 0x1200040003000101ULL;
 for (unsigned i = 0; i < 1024; ++i) for (unsigned n = 0; n < 9; ++n) {
  unsigned long long a[6]{};
  for (unsigned j = 0; j < 5; ++j) {random ^= random << 13;random ^= random >> 7;random ^= random << 17;a[j] = random;}
  auto expected = oracle(n, a);
  expected = n == 7 ? expected ^ bool(delta) : expected + delta;
  if (ioctl(fd, _IOWR(0xe7, n == 8 ? 9 : n, unsigned long long[6]), a) || a[5] != expected) {
   fprintf(stderr,"sample i=%u n=%u actual=%llu expected=%llu errno=%d\n",i,n,a[5],expected,errno);
   return false;
  }
  ++count;
 }
 return true;
}
int main(int argc, char **argv)
{
 if (argc == 2 && !strcmp(argv[1], "--native")) {
  int fd = open("/dev/sc-slot-fixture", O_RDWR);if (fd < 0) return 7;
  unsigned long long count = 0;bool matched = samples(fd, 0, count);::close(fd);
  std::ofstream result("/output/native.csv");result << "calls,differences,bpf_loads\n" << count << ',' << !matched << ",0\n";
  return matched ? 0 : 5;
 }
 if (argc != 7) return 2;
 auto *native = btf__parse("/sys/kernel/btf/vmlinux", nullptr);
 if (libbpf_get_error(native)) return 2;
 Loaded programs[3];
 for (unsigned i = 0; i < 3; ++i) {
  programs[i] = load(argv[i + 1], "sc_slot_fixture_0", argv[5], "/output/source-" + std::to_string(i));
  if (programs[i].rc) return 3;
 }
 Loaded manager = load(argv[4], nullptr, nullptr, "/output/manager");
 if (manager.rc) return 4;
 std::ofstream journal("/output/journal.csv");journal << "step,transport_rc,result,state,descriptor,recovery\n";
 std::ofstream checks("/output/checks.csv");checks << "case,result,expected,matched\n";
 auto check = [&](const std::string &name, long value, long expected) {
  checks << name << ',' << value << ',' << expected << ',' << (value == expected) << '\n';checks.flush();
  if (value != expected) {fprintf(stderr, "control %s: %ld expected %ld\n", name.c_str(), value, expected);exit(5);}
 };
 // Cover every original missing-site input without invoking its body or
 // inventing a program contract. EBADF establishes only that site discovery
 // reaches the deliberately invalid program descriptor; no publication occurs.
 Loaded sites = load(argv[4], nullptr, nullptr, "/output/original-sites");if (sites.rc) return 4;
 std::ifstream cohort(argv[6]);std::string symbol;int expected;
 std::ofstream site_rows("/output/original-sites.csv");site_rows << "function,native_btf_id,result,expected,matched\n";
 unsigned site_count = 0;
 while (cohort >> symbol >> expected) {
  int id = btf__find_by_name_kind(native, symbol.c_str(), BTF_KIND_FUNC);
  rt_entry_request one{};one.count = 1;
  one.entries[0] = {unsigned(id), 0, unsigned(-1), unsigned(-1)};
  int result = id > 0 ? request(sites, one, journal, "original-site-" + symbol) : id;
  site_rows << symbol << ',' << id << ',' << result << ',' << expected << ',' << (result == expected) << '\n';site_rows.flush();
  check("original-site-" + symbol, result, expected);++site_count;
 }
 check("original_class_size", site_count, 56);close(sites);
 rt_entry_request original{};original.count = 9;
 for (unsigned i = 0; i < 9; ++i) {
  std::string name = i == 8 ? "sc_slot_ftrace" : "sc_slot_fixture_" + std::to_string(i);
  int n = btf__find_by_name_kind(native, name.c_str(), BTF_KIND_FUNC);
  int c = btf__find_by_name_kind(bpf_object__btf(programs[0].object), name.c_str(), BTF_KIND_FUNC);
  if (n <= 0 || c <= 0) return 6;
  original.entries[i] = {unsigned(n), unsigned(c), unsigned(programs[0].fd), unsigned(programs[1].fd)};
 }
 int device = open("/dev/sc-slot-fixture", O_RDWR);if (device < 0) return 7;
 unsigned long long pairs = 0;
 check("native_oracle", samples(device, 0, pairs), true);
 unsigned long long ignored[6]{};errno = 0;
 check("kprobes_disabled", ioctl(device, _IOWR(0xe7, 8, unsigned long long[6]), ignored) < 0 ? -errno : 0, -EOPNOTSUPP);
 // Force stock ftrace to refuse the mixed set only after its native slots
 // have changed. The transaction must restore all eight LLVM NOPs/semantics.
 Loaded blocker = load(argv[4], nullptr, nullptr, "/output/ftrace-blocker");if (blocker.rc) return 8;
 auto blocked = original;blocked.count = 1;blocked.entries[0] = original.entries[8];
 check("ftrace_blocker_open", request(blocker, blocked, journal, "blocker-open"), 0);
 blocked.operation = 1;blocked.from = 0;blocked.to = 1;
 check("ftrace_blocker_switch", request(blocker, blocked, journal, "blocker-switch"), 0);
 Loaded transaction = load(argv[4], nullptr, nullptr, "/output/transaction");if (transaction.rc) return 8;
 auto mixed = original;
 for (unsigned i = 0; i < 9; ++i) {
  std::string name = i == 8 ? "sc_slot_ftrace" : "sc_slot_fixture_" + std::to_string(i);
  mixed.entries[i].compiled_function = btf__find_by_name_kind(bpf_object__btf(programs[1].object), name.c_str(), BTF_KIND_FUNC);
  mixed.entries[i].first = programs[1].fd;mixed.entries[i].second = programs[0].fd;
 }
 check("mixed_transaction_open", request(transaction, mixed, journal, "transaction-open"), 0);
 mixed.operation = 1;mixed.from = 0;mixed.to = 1;
 check("mixed_conflict", request(transaction, mixed, journal, "transaction-failure"), -EINVAL);
 check("mixed_rollback_state", mixed.state, 0);
 check("mixed_rollback_outputs", samples(device, 0, pairs), true);
 mixed.operation = 3;check("mixed_close", request(transaction, mixed, journal, "transaction-close"), 0);close(transaction);
 blocked.operation = 3;check("ftrace_blocker_close", request(blocker, blocked, journal, "blocker-close"), 0);close(blocker);
 auto state = original;
 check("open_eight_slots_and_ftrace", request(manager, state, journal, "open"), 0);
 check("unpublished_state", state.state, 0);
 state.operation = 1;state.from = 0;state.to = 1;
 check("publish_first", request(manager, state, journal, "first"), 0);
 check("first_outputs", samples(device, 0, pairs), true);
 // A second journal may prepare the same symbols, but cannot own the text.
 Loaded rival = load(argv[4], nullptr, nullptr, "/output/rival");if (rival.rc) return 8;
 auto competing = original;
 check("rival_preparation", request(rival, competing, journal, "rival-open"), 0);
 competing.operation = 1;competing.from = 0;competing.to = 1;
 check("exclusive_owner", request(rival, competing, journal, "rival-switch"), -EBUSY);
 competing.operation = 3;check("rival_close", request(rival, competing, journal, "rival-close"), 0);close(rival);
 Loaded refused = load(argv[4], nullptr, nullptr, "/output/refusals");if (refused.rc) return 8;
 auto invalid = original;invalid.count = 1;invalid.entries[0].compiled_function = original.entries[1].compiled_function;
 check("wrong_export", request(refused, invalid, journal, "wrong-export"), -EPROTOTYPE);
 invalid = original;invalid.count = 1;
 invalid.entries[0].native_function = btf__find_by_name_kind(native, "sc_slot_unreserved", BTF_KIND_FUNC);
 check("unreserved_entry", request(refused, invalid, journal, "unreserved"), -ENOENT);close(refused);
 state.from = 0;state.to = 2;check("stale_generation", request(manager, state, journal, "stale"), -ESTALE);
 state.from = 1;state.to = 2;check("publish_second", request(manager, state, journal, "second"), 0);
 check("second_outputs", samples(device, 41, pairs), true);
 // Rebind in reverse symbol order while generation 2 stays active. The old
 // executable/authority references remain owned by their original symbols.
 auto rebound = original;rebound.operation = 6;rebound.from = 2;
 for (unsigned i = 0; i < 9; ++i) {
  auto entry = original.entries[8 - i];
  std::string name = i == 0 ? "sc_slot_ftrace" : "sc_slot_fixture_" + std::to_string(8 - i);
  entry.compiled_function = btf__find_by_name_kind(bpf_object__btf(programs[2].object), name.c_str(), BTF_KIND_FUNC);
  entry.first = entry.second = programs[2].fd;rebound.entries[i] = entry;
 }
 check("reordered_rebind", request(manager, rebound, journal, "rebind"), 0);
 close(programs[0]);close(programs[2]);
 state.from = 2;state.to = 1;check("publish_rebound", request(manager, state, journal, "rebound"), 0);
 check("rebound_outputs", samples(device, 83, pairs), true);
 std::atomic<bool> running{true};std::atomic<unsigned long long> concurrent{0}, differences{0};
 std::vector<std::thread> workers;
 for (unsigned cpu = 0; cpu < 4; ++cpu) workers.emplace_back([&, cpu] {
  unsigned long long a[6]{cpu + 1, 3, 4, 5, 6, 0};
  while (running.load()) for (unsigned n = 0; n < 9; ++n) {
   auto base = oracle(n, a);
   if (ioctl(device, _IOWR(0xe7, n == 8 ? 9 : n, unsigned long long[6]), a) || (n == 7 ? a[5] > 1 : (a[5] != base && a[5] != base + 41 && a[5] != base + 83))) ++differences;
   ++concurrent;
  }
 });
 for (unsigned i = 0; i < 32; ++i) {
  state.from = i % 2 ? 2 : 1;state.to = i % 2 ? 1 : 2;
  check("concurrent_switch_" + std::to_string(i), request(manager, state, journal, "concurrent"), 0);
 }
 state.operation = 3;check("restore_close", request(manager, state, journal, "close"), 0);
 running = false;for (auto &worker : workers) worker.join();
 check("concurrent_differences", differences, 0);check("concurrent_calls_present", concurrent > 0, true);
 check("restored_outputs", samples(device, 0, pairs), true);
 std::ofstream summary("/output/summary.csv");summary << "measure,value\nhost_mock_runs,0\nKVM_reserved_entries,8\nKVM_existing_ftrace_entries,1\nKVM_complete_result_pairs," << pairs << "\nKVM_concurrent_calls," << concurrent << "\nKVM_concurrent_differences," << differences << "\noriginal_functions_admitted,0\noriginal_functions_linked,0\n";
 ::close(device);close(manager);close(programs[1]);btf__free(native);return 0;
}
