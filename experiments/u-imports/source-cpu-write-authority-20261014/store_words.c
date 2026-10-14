// SPDX-License-Identifier: GPL-2.0-only
// Private instruction-family control; this is not an original kernel body.
struct timespec64 { long tv_sec, tv_nsec; };
__attribute__((noinline)) void store_words(struct timespec64 *p, unsigned long value) {
  if (!p) return;
  unsigned char *bytes=(void *)p;
  asm volatile("movb %1,%0":"=m"(bytes[0]):"r"((unsigned char)value));
  asm volatile("movw %1,%0":"=m"(*(unsigned short *)(bytes+2)):"r"((unsigned short)value));
  asm volatile("movl %1,%0":"=m"(*(unsigned int *)(bytes+4)):"r"((unsigned int)value));
  asm volatile("movq %1,%0":"=m"(*(unsigned long *)(bytes+8)):"r"(value));
}
#ifndef NATIVE
__attribute__((section("syscall"))) unsigned words_entry(unsigned long *input) {
  struct timespec64 local={(long)input[0],(long)input[1]};
  store_words(&local,input[0]^input[1]);
  unsigned long a=local.tv_sec,b=local.tv_nsec;
  input[22]=a; input[23]=b;
  return (unsigned)(a^b^(a>>32)^(b>>32));
}
char words_license[] __attribute__((section("license")))="GPL";
#endif
