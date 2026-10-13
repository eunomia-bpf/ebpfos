// SPDX-License-Identifier: GPL-2.0-only
// One generic REP byte-copy family with zero-length NULL calls.
typedef unsigned long word;
typedef unsigned char byte;
__attribute__((noinline)) word copy_bytes(void *destination, const void *source, word size)
{
 if (size > 64) return ~0UL;
 asm volatile("1: rep movsb\n2:\n"
   ".pushsection __ex_table,\"aM\",@progbits,12\n.balign 4\n"
   ".long 1b - .\n.long 2b - .\n.long 3\n.popsection\n"
   : "+D"(destination), "+S"(source), "+c"(size) : : "memory");
 return size;
}
// An address value has a checked scalar consumer and no dereference.
#define USER __attribute__((btf_type_tag("user")))
__attribute__((noinline)) word consume_address(const void USER *address
    __attribute__((btf_decl_tag("arg:address"))))
{
 return ((word)address * 17) ^ 0x71;
}
// This wrapper's prototype is recovered from the real unchanged calls.
__attribute__((noinline)) word forward_copy(void *destination, const void *source, word size, const void USER *address)
{
 return copy_bytes(destination, source, size) ^ consume_address(address);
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
  result = forward_copy(destination + 1, destination, size, (const void *)r->argument[3]);
 } else result = forward_copy(destination, source, size, (const void *)r->argument[3]);
 word empty = forward_copy((void *)0, (const void *)0, 0, (const void *)r->argument[3]);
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
