// SPDX-License-Identifier: GPL-2.0-only
// Generic original-width copy; the native oracle retains the source assembly.
typedef unsigned long word;
typedef unsigned char byte;
#ifndef BUFFER_ADDRESS_SEED
#define BUFFER_ADDRESS_SEED 0
#endif
#ifndef BUFFER_INTEGER_CURSOR
#define BUFFER_INTEGER_CURSOR 0
#endif
#ifndef BUFFER_NONNULL_CALLERS
#define BUFFER_NONNULL_CALLERS 0
#endif
#ifndef BUFFER_COMPARE_READERS
#define BUFFER_COMPARE_READERS 0
#endif
#ifndef BUFFER_OFFSET_COPY
#define BUFFER_OFFSET_COPY 0
#endif
#ifndef BUFFER_NUMERIC_OUTPUT
#define BUFFER_NUMERIC_OUTPUT 0
#endif
#ifndef BUFFER_PACKED_SPAN
#define BUFFER_PACKED_SPAN 0
#endif
#ifndef BUFFER_LITERAL_RECORDS
#define BUFFER_LITERAL_RECORDS 0
#endif
#if BUFFER_LITERAL_RECORDS
struct literal_record { unsigned short flags, bit; word value; };
static const struct literal_record literal_first[] = {
 {1, 3, 17}, {1, 17, 29}, {1, 55, 43}, {0, 0, 0}
};
static const struct literal_record literal_second[] = {
 {1, 61, 59}, {1, 7, 71}, {1, 32, 83}, {0, 0, 0}
};
static volatile word literal_bitmap[1];
__attribute__((noinline)) word literal_record_match(const struct literal_record *table)
{
 for (const struct literal_record *p=table; p->flags & 1; ++p)
  if (literal_bitmap[p->bit >> 6] & (1UL << (p->bit & 63)))return p->value;
 return 0;
}
#endif
#ifndef BUFFER_USER_VALUE
#define BUFFER_USER_VALUE 0
#endif
#if BUFFER_USER_VALUE
__attribute__((noinline)) word user_value(
    const void __attribute__((btf_type_tag("user"))) *address, word count, word bound)
{
 return (word)address ^ (count > bound ? bound : count);
}
#endif
#if !defined(BUFFER_USER_ADDRESS_ONLY) || !BUFFER_USER_ADDRESS_ONLY
#if BUFFER_PACKED_SPAN
word copy_fixed_width(void *, const void *, word);
// The late pointers move ahead of the count in the physical five-slot ABI.
// These source preconditions must retain their relation after that move.
__attribute__((noinline)) word packed_span(unsigned salt, word count,
    unsigned mode, unsigned padding,
    void *destination __attribute__((btf_decl_tag("arg:sz:1"))),
    const void *source __attribute__((btf_decl_tag("arg:sz:1"),
                                     btf_decl_tag("arg:readonly"))))
{
 if (count > 8) return ~0UL;
 return copy_fixed_width(destination, source, count) + count + salt + mode + padding;
}
#endif
#if BUFFER_NUMERIC_OUTPUT
__attribute__((noinline)) word numeric_output(void *destination, const void *source,
                                           word number)
{
 byte *to = destination;
 word written = 0;
 for (unsigned i = 0; i < 16 && number; ++i) {
  *to++ = (byte)(number % 10) ^ *(const byte *)source;
  number /= 10;
  ++written;
 }
 return written;
}
#endif
#if BUFFER_OFFSET_COPY
__attribute__((noinline)) word offset_copy(void *destination, const void *source,
                                        word size, unsigned offset)
{
 if (size > 8) return ~0UL;
 byte *to = (byte *)destination + (offset & 3);
 const byte *from = source;
 while (size) { *to++ = *from++; --size; }
 return size;
}
#endif
#if BUFFER_COMPARE_READERS
__attribute__((noinline)) int compare_bytes(const void *a, const void *b, word n)
{
 if (n > 64) return 256;
 const byte *left = a, *right = b;
 while (n) {
  byte x = *left++, y = *right++;
  if (x != y) return (int)x - y;
  --n;
 }
 return 0;
}
#endif
#if BUFFER_INTEGER_CURSOR
typedef word cursor;
#define CURSOR(value) ((word)(value))
#else
typedef byte *cursor;
#define CURSOR(value) ((byte *)(value))
#endif
#define READ(bits, suffix, type, bytes) do { \
 type value = BUFFER_ADDRESS_SEED ? (type)(word)from : 0; \
 asm goto volatile("1: mov" suffix " %1,%0\n" \
   ".pushsection __ex_table,\"aM\",@progbits,12\n.balign 4\n" \
   ".long 1b - .\n.long %l[fault] - .\n.long 3\n.popsection\n" \
   : "+r"(value) : "m"(*(const type *)from) : "memory" : fault); \
 __builtin_memcpy((void *)to, &value, bytes); \
 to += bytes; from += bytes; left -= bytes; \
} while (0)
__attribute__((noinline)) word copy_fixed_width(void *destination, const void *source, word size)
{
 if (size > 64) return ~0UL;
 cursor to = CURSOR(destination), from = CURSOR(source); word left = size;
 while (left >= 8) READ(64, "q", word, 8);
 if (left >= 4) READ(32, "l", unsigned, 4);
 if (left >= 2) READ(16, "w", unsigned short, 2);
 if (left) READ(8, "b", byte, 1);
 return left;
fault:
 return 1;
}
#undef READ
#endif
struct request { word argument[5], result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct request *r)
{
#if defined(BUFFER_USER_ADDRESS_ONLY) && BUFFER_USER_ADDRESS_ONLY
 word address=user_value((const void __attribute__((btf_type_tag("user"))) *)
     r->argument[0],r->argument[1],r->argument[2]);
 word empty=user_value((const void __attribute__((btf_type_tag("user"))) *)0,
     r->argument[1],r->argument[2]);
 r->argument[0]=address;r->argument[1]=empty;
 r->result=address ^ empty;
 return 0;
#else
 byte source[80], destination[80];
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 80; ++i) {
  source[i] = (byte)(r->argument[1] + i * 17);
  destination[i] = (byte)(0xa5 ^ (i * 13));
 }
 word size = r->argument[0] % 65;
 word result;
 if (r->argument[2] & 1)
  result = copy_fixed_width(destination + 1, destination, size);
 else if (r->argument[3] & 1)
  result = copy_fixed_width(destination + 3, source + 1, size);
 else result = copy_fixed_width(destination, source, size);
 // Both caller sets keep the zero-size path. The original set also retains
 // NULL operands; the non-null set uses the same private object addresses.
 word empty = BUFFER_NONNULL_CALLERS ? copy_fixed_width(destination, source, 0) :
     copy_fixed_width((void *)0, (const void *)0, 0);
#if BUFFER_LITERAL_RECORDS
 literal_bitmap[0] = r->argument[1] ^ (r->argument[2] << 17) ^ r->argument[3];
 result ^= literal_record_match(literal_first);
 result ^= literal_record_match(literal_second) << 8;
#endif
#if BUFFER_USER_VALUE
 word user = user_value((const void __attribute__((btf_type_tag("user"))) *)
     r->argument[1], r->argument[2], r->argument[3]);
 user ^= user_value((const void __attribute__((btf_type_tag("user"))) *)0, size, 0);
 result ^= user;
#endif
#if BUFFER_PACKED_SPAN
 word span = packed_span((unsigned)r->argument[1], size & 7,
     (unsigned)r->argument[2], (unsigned)r->argument[3], destination + 3, source + 1);
 span ^= packed_span(7, 0, 11, 13, (void *)0, (const void *)0);
 result ^= span;
#endif
#if BUFFER_COMPARE_READERS
 // Counted readers retain probe-only contracts, independently of copy spans.
 // Exercise equal, unequal and zero-length NULL inputs in the same control.
 word comparison = (word)compare_bytes(destination, source, size);
 comparison ^= (word)compare_bytes(source, source, size);
 comparison ^= (word)compare_bytes((void *)0, (const void *)0, 0);
 empty ^= comparison;
#endif
#if BUFFER_OFFSET_COPY
 empty ^= offset_copy(destination, source, size % 9, (unsigned)r->argument[4]);
#endif
#if BUFFER_NUMERIC_OUTPUT
 word number = size ? (r->argument[1] << 32) ^ r->argument[2] : 0;
 empty ^= numeric_output(destination, source, number);
#endif
 word complete = 0;
#pragma clang loop unroll(disable)
 for (unsigned i = 0; i < 80; ++i) complete = (complete * 131) ^ destination[i];
 r->argument[0] = result;
 r->argument[1] = complete;
 r->argument[2] = empty;
 r->argument[3] = destination[79];
 r->argument[4] = size;
 r->result = result ^ complete;
 return 0;
#endif
}
char control_license[] __attribute__((section("license"))) = "GPL";
