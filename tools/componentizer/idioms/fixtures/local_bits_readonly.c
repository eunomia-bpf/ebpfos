// SPDX-License-Identifier: GPL-2.0-only OR MIT
// OR with zero changes no value, but the instruction still needs write authority.
const unsigned short frozen __attribute__((aligned(2),section(".rodata.local"))) = 7;
__attribute__((section("syscall"),used))
int write_closure_driver(void *unused) {
  __asm__ volatile("orw %1,%0":"=m"(*(unsigned short *)&frozen)
      :"i"((unsigned short)0),"m"(frozen));
  return 0;
}
char local_bits_license[] __attribute__((section("license"),used))="GPL";
