// SPDX-License-Identifier: GPL-2.0-only
// Generic byte-copy followed by an exact scalar suffix clear.
typedef unsigned long word;
typedef unsigned char byte;
__attribute__((noinline)) word remaining_count(word n) { return n / 3; }
__attribute__((noinline)) word copy_clear_suffix(void *destination, const void *source, word size)
{
 if (size > 64) return ~0UL;
 word original = size;
 void *base = destination;
 asm volatile("1: rep movsb\n2:\n"
   ".pushsection __ex_table,\"aM\",@progbits,12\n.balign 4\n"
   ".long 1b - .\n.long 2b - .\n.long 3\n.popsection\n"
   : "+D"(destination), "+S"(source), "+c"(size) : : "memory");
 word left = remaining_count(original);
 __builtin_memset((byte *)base + (original - left), 0x59, left);
 return size;
}
struct request { word argument[5], result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct request *r)
{
 byte source[64], destination[64];
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 64; ++i) {
  source[i] = (byte)(r->argument[1] + i * 17);
  destination[i] = (byte)(0xa5 ^ (i * 13));
 }
 word size = r->argument[0] % 65;
 word result;
 if (r->argument[2] & 1) {
  size %= 64;
  result = copy_clear_suffix(destination + 1, destination, size);
 } else result = copy_clear_suffix(destination, source, size);
 word empty = copy_clear_suffix((void *)0, (const void *)0, 0);
 word complete = 0;
#pragma clang loop unroll(disable)
 for (unsigned i = 0; i < 64; ++i) complete = (complete * 131) ^ destination[i];
 r->argument[0] = result;
 r->argument[1] = complete;
 r->argument[2] = empty;
 r->argument[3] = destination[63];
 r->argument[4] = size;
 r->result = result ^ complete;
 return 0;
}
char control_license[] __attribute__((section("license"))) = "GPL";
