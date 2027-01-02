// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Admission control: even a failed x86 CMPXCHG requires writable memory.
typedef unsigned long u64;
const u64 frozen __attribute__((aligned(8), section(".rodata.local"))) = 7;
__attribute__((section("syscall"), used))
int write_closure_driver(void *unused) {
  u64 expected = 8, desired = 9;
  __asm__ volatile("cmpxchgq %2,%1" : "+a"(expected), "+m"(*(u64 *)&frozen)
                   : "r"(desired) : "memory");
  return expected == 7 ? 0 : 1;
}
char local_compare_license[] __attribute__((section("license"), used)) = "GPL";
