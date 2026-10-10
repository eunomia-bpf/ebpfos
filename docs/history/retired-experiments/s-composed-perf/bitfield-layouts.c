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

/* Explicit record alignment is also absent from BTF. The leaf bytes are
 * identical and aligned in both layouts, but the nested record is not.
 */
struct s_bf_bytes { char bytes[8]; };
struct s_bf_aligned_bytes { char bytes[8]; } __attribute__((aligned(8)));
struct s_bf_bytes_outer { char prefix; struct s_bf_bytes inner; } __attribute__((packed));
struct s_bf_aligned_bytes_outer {
    char prefix; struct s_bf_aligned_bytes inner;
} __attribute__((packed));
struct s_bf_bytes_safe_outer { unsigned long prefix; struct s_bf_aligned_bytes inner; };
struct s_bf_compact_bytes_outer {
    char prefix; struct { char bytes[7]; } inner;
} __attribute__((packed));
struct s_bf_bytes_memory_outer {
    char prefix; struct s_bf_aligned_bytes inner; unsigned int suffix;
} __attribute__((packed));
unsigned long s_bf_bytes_natural(unsigned long a, struct s_bf_bytes_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bytes[3] + c; }
unsigned long s_bf_bytes_overaligned(unsigned long a, struct s_bf_aligned_bytes_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bytes[3] + c; }
unsigned long s_bf_bytes_safe(unsigned long a, struct s_bf_bytes_safe_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bytes[3] + c; }
unsigned long s_bf_bytes_compact(unsigned long a, struct s_bf_compact_bytes_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bytes[3] + c; }
unsigned long s_bf_bytes_memory(unsigned long a, struct s_bf_bytes_memory_outer b, unsigned long c)
{ return a + b.prefix + b.inner.bytes[3] + b.suffix + c; }
struct s_bf_bytes_outer s_bf_bytes_return_natural(unsigned long value)
{ return (struct s_bf_bytes_outer){.prefix = value, .inner = {{1, 2, 3}}}; }
struct s_bf_aligned_bytes_outer s_bf_bytes_return_overaligned(unsigned long value)
{ return (struct s_bf_aligned_bytes_outer){.prefix = value, .inner = {{1, 2, 3}}}; }
struct s_bf_bytes_safe_outer s_bf_bytes_return_safe(unsigned long value)
{ return (struct s_bf_bytes_safe_outer){.prefix = value, .inner = {{1, 2, 3}}}; }
struct s_bf_compact_bytes_outer s_bf_bytes_return_compact(unsigned long value)
{ return (struct s_bf_compact_bytes_outer){.prefix = value, .inner = {{1, 2, 3}}}; }

/* Identical BTF can also conceal padding between native stack arguments. */
struct s_bf_stack_pair { unsigned long first, second; };
struct s_bf_aligned_stack_pair { unsigned long first, second; } __attribute__((aligned(16)));
unsigned long s_bf_stack_natural(unsigned long a, unsigned long b, unsigned long c,
    unsigned long d, unsigned long e, unsigned long f, unsigned long g, struct s_bf_stack_pair pair)
{ return a + b + c + d + e + f + g + pair.first + pair.second; }
unsigned long s_bf_stack_overaligned(unsigned long a, unsigned long b, unsigned long c,
    unsigned long d, unsigned long e, unsigned long f, unsigned long g, struct s_bf_aligned_stack_pair pair)
{ return a + b + c + d + e + f + g + pair.first + pair.second; }
unsigned long s_bf_stack_safe(unsigned long a, unsigned long b, unsigned long c,
    unsigned long d, unsigned long e, unsigned long f, struct s_bf_aligned_stack_pair pair)
{ return a + b + c + d + e + f + pair.first + pair.second; }
