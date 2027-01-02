// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long long u64;
struct returning_input { u64 n, seed, which, record[128]; } returning_input;
extern u64 outer_group(u64, u64, void *) __asm__("outer.group");
extern u64 once_group(u64, u64, void *) __asm__("once.group");
extern u64 output_group(u64, u64, void *) __asm__("output_parent.group");
extern u64 once_step(u64, u64, void *) __asm__("once.step");
#ifdef RETURNING_BAD_NONNULL_CALL
extern u64 output_step(u64, u64, void *, void *) __asm__("output_leaf.step");
#endif
__attribute__((section("syscall"))) int returning_entry(void *ctx) {
  (void)ctx;
#ifdef RETURNING_BAD_NONNULL_CALL
  if (returning_input.which == 4)
    return output_step(returning_input.n, returning_input.seed, (void *)0, returning_input.record);
#endif
  if (returning_input.which == 0)
    return outer_group(returning_input.n, returning_input.seed, returning_input.record);
  if (returning_input.which == 1)
    return once_group(returning_input.n, returning_input.seed, returning_input.record);
  if (returning_input.which == 3)
    return once_step(returning_input.n, returning_input.seed, returning_input.record);
  return output_group(returning_input.n, returning_input.seed, returning_input.record);
}
char returning_license[] __attribute__((section("license"))) = "GPL";
