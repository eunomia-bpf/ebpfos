// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic C fixture: no kernel function is rewritten.
typedef unsigned int u32;
typedef unsigned long long u64;
typedef u64 (*callback)(u32);
#ifdef I_EXTRA_MAP
// Exercise distinct private map symbols after optimizer internalization.
struct fixture_map { int (*type)[2]; int (*max_entries)[1]; int *key; u64 *value; };
static struct fixture_map fixture_guard __attribute__((section(".maps"))) = {};
static u64 *(*fixture_lookup)(void *, const void *) = (void *)1;
#endif
#ifdef I_STATIC_KEY
// Real Linux key; the diagnostic does not install any kernel target.
struct static_call_key { void *func; unsigned long type; };
// Candidate discovery removes this diagnostic initializer; dispatch reads the
// native key with the stock helper. No copy reaches the loaded component.
struct static_call_key __SCK__pv_steal_clock = { 0, 1 };
#ifdef I_STATIC_SELECTED_QUERY
struct static_call_key __SCK__apic_call_native_eoi = { 0, 1 };
#endif
extern u64 __SCT__pv_steal_clock(u32);
#ifdef I_STATIC_KERNEL_TARGET
// Body supplied by automatic C compilation and ordinary IR composition.
extern u64 native_steal_clock(u32);
#endif
#endif
struct state { callback target; u32 argument, pad; u64 result; };
extern u64 bpf_ebpfos_effect_tsc(u32 ordered);
__attribute__((noinline)) u64 fixture_add(u32 value) { return (u64)value + 17; }
__attribute__((noinline)) u64 fixture_mul(u32 value) { return (u64)value * 3; }
volatile struct state fixture_state = { fixture_add, 7, 0, 0 };
// Whole-program candidates in the same ops member; the scalar ABI matches.
const struct state fixture_tables[] = {
  {fixture_add, 0, 0, 0}, {fixture_mul, 0, 0, 0}, {bpf_ebpfos_effect_tsc, 0, 0, 0}
#ifdef I_STATIC_KERNEL_TARGET
  , {native_steal_clock, 0, 0, 0}
#endif
};
__attribute__((noinline)) static u64 fixture_invoke(callback target, u32 argument) {
  return target(argument);
}
__attribute__((section("syscall"), used)) int fixture(void *context) {
  (void)context;
#ifdef I_EXTRA_MAP
  int key = 0;
  u64 *guard = fixture_lookup(&fixture_guard, &key);
  if (!guard || *guard) return -14;
#endif
#ifdef I_STATIC_KEY
  if (fixture_state.argument == ~0U) {
#ifdef I_STATIC_QUERY_ONLY
#ifdef I_STATIC_SELECTED_QUERY
    struct static_call_key *key = fixture_state.target ?
        &__SCK__apic_call_native_eoi : &__SCK__pv_steal_clock;
    if ((u64)fixture_state.target == ~0ULL) key = (void *)0;
    fixture_state.result = (u64)*(void *volatile *)&key->func;
#else
    fixture_state.result = (u64)__SCK__pv_steal_clock.func;
#endif
#elif defined(I_STATIC_QUERY)
    fixture_state.result = ((callback)__SCK__pv_steal_clock.func)(0);
#else
    fixture_state.result = __SCT__pv_steal_clock(0);
#endif
    return 0;
  }
#endif
  fixture_state.result = fixture_invoke(fixture_state.target, fixture_state.argument);
  return 0;
}
char fixture_license[] __attribute__((section("license"), used)) = "GPL";
