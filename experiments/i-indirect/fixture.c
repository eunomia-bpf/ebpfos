// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic C fixture: no kernel function is rewritten.
typedef unsigned int u32;
typedef unsigned long long u64;
typedef u64 (*callback)(u32);
struct state { callback target; u32 argument, pad; u64 result; };
extern u64 bpf_ebpfos_effect_tsc(u32 ordered);
__attribute__((noinline)) u64 fixture_add(u32 value) { return (u64)value + 17; }
__attribute__((noinline)) u64 fixture_mul(u32 value) { return (u64)value * 3; }
volatile struct state fixture_state = { fixture_add, 7, 0, 0 };
// Whole-program candidates in the same ops member; the scalar ABI matches.
const struct state fixture_tables[] = {
  {fixture_add, 0, 0, 0}, {fixture_mul, 0, 0, 0}, {bpf_ebpfos_effect_tsc, 0, 0, 0}
};
__attribute__((noinline)) static u64 fixture_invoke(callback target, u32 argument) {
  return target(argument);
}
__attribute__((section("syscall"), used)) int fixture(void *context) {
  (void)context;
  fixture_state.result = fixture_invoke(fixture_state.target, fixture_state.argument);
  return 0;
}
char fixture_license[] __attribute__((section("license"), used)) = "GPL";
