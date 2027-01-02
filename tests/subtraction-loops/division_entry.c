// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long long u64;
typedef unsigned u32;
extern u32 iter_div_u64_rem(u64, u32, u64 *);
struct division_input {
  u64 dividend;
  u32 divisor, padding;
  u64 left, remainder, right, quotient;
};
struct division_input division_input;
__attribute__((section("syscall"))) int division_entry(void *context) {
  division_input.quotient=iter_div_u64_rem(division_input.dividend,
      division_input.divisor,&division_input.remainder);
  return 0;
}
char division_license[] __attribute__((section("license")))="GPL";
