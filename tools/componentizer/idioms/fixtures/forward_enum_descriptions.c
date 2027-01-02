// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic BTF control: a forward enum appears in a nested callback signature.
// Its complete definition belongs to the matching kernel image. No callback
// is executed; ordinary scalar field accesses exercise the unchanged body.
typedef unsigned long word;
enum intel_cpu_type;
struct data {
  word bias;
  enum intel_cpu_type (*callback)(void);
  word mask;
};
struct data state = { 0x123456789abcdefUL, (void *)0, 0x9876543210fedcbaUL };
__attribute__((noinline)) word enum_mix(word value, word mask)
{
  return (value * 123 + state.bias) ^ (mask & state.mask);
}
struct input { word argument[5]; word result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input)
{
  input->result = enum_mix(input->argument[0], input->argument[1]);
  return 0;
}
char __v_license[] __attribute__((section("license"), used)) = "GPL";
