// SPDX-License-Identifier: GPL-2.0-only
// Native frontend ABI oracle, never linked into the product or guest kernel.
struct s_bf_bits { unsigned long bit : 1; };
struct s_bf_compact_bits { unsigned long bit : 1; } __attribute__((packed));
struct s_bf_bits_pad { unsigned long bit : 1; char tail[7]; };
struct s_bf_packed_bits_pad {
    unsigned long bit : 1;
    char tail[7];
} __attribute__((packed));
struct s_bf_outer { char prefix; struct s_bf_bits_pad inner; } __attribute__((packed));
struct s_bf_packed_outer {
    char prefix;
    struct s_bf_packed_bits_pad inner;
} __attribute__((packed));
struct s_bf_compact_outer {
    char prefix;
    struct s_bf_compact_bits inner;
} __attribute__((packed));
struct s_bf_aligned_outer { unsigned long prefix; struct s_bf_bits inner; };
struct s_bf_memory_outer {
    char prefix;
    struct s_bf_bits_pad inner;
    unsigned int suffix;
} __attribute__((packed));

unsigned long s_bf_natural(unsigned long a, struct s_bf_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bit + b.inner.tail[3] + c; }
unsigned long s_bf_packed(unsigned long a, struct s_bf_packed_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bit + b.inner.tail[3] + c; }
unsigned long s_bf_compact(unsigned long a, struct s_bf_compact_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bit + c; }
unsigned long s_bf_aligned(unsigned long a, struct s_bf_aligned_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bit + c; }
unsigned long s_bf_definite_memory(unsigned long a, struct s_bf_memory_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bit + b.inner.tail[3] + b.suffix + c; }

struct s_bf_outer s_bf_return_natural(unsigned long value)
{ return (struct s_bf_outer){.prefix = value, .inner = {.bit = value & 1, .tail = {1, 2, 3}}}; }
struct s_bf_packed_outer s_bf_return_packed(unsigned long value)
{ return (struct s_bf_packed_outer){.prefix = value, .inner = {.bit = value & 1, .tail = {1, 2, 3}}}; }
struct s_bf_compact_outer s_bf_return_compact(unsigned long value)
{ return (struct s_bf_compact_outer){.prefix = value, .inner = {.bit = value & 1}}; }
struct s_bf_aligned_outer s_bf_return_aligned(unsigned long value)
{ return (struct s_bf_aligned_outer){.prefix = value, .inner = {.bit = value & 1}}; }
