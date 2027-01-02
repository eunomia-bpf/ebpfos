/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[5]; };
struct answer closure_answer SEC(".bss.answer");
SEC("syscall") int write_closure_driver(const struct request *request) {
  closure_answer.values[0] = *(volatile unsigned long *)__builtin_frame_address(0);
  return 0;
}
char frame_dereference_license[] SEC("license") = "GPL";
