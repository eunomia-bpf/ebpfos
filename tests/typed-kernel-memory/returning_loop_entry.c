// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long long u64;
struct returning_input { u64 n, seed, which, record[32]; } returning_input;
extern u64 scalar_group(u64, u64, void *) __asm__("scalar.group");
extern u64 nested_group(u64, u64, void *) __asm__("nested.group");
extern u64 local_group(u64, u64, void *) __asm__("local.group");
__attribute__((section("syscall"))) int returning_entry(void *ctx) {
  (void)ctx;
  if (returning_input.which == 0)
    return scalar_group(returning_input.n, returning_input.seed, returning_input.record);
  if (returning_input.which == 1)
    return nested_group(returning_input.n, returning_input.seed, returning_input.record);
  return local_group(returning_input.n, returning_input.seed, returning_input.record);
}
char returning_license[] __attribute__((section("license"))) = "GPL";
