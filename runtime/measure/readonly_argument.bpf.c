// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
#define TAG(value) __attribute__((btf_decl_tag(value)))
#define NOINLINE __attribute__((noinline))
const unsigned data=7;
volatile unsigned branch;
#if CASE == 15
volatile unsigned long byte_offset;
#endif
#if CASE == 6
struct {
 __uint(type,BPF_MAP_TYPE_ARRAY);
 __uint(max_entries,1);
 __type(key,unsigned);
 __type(value,unsigned short);
} short_values SEC(".maps");
#endif
#if CASE == 13
typedef unsigned oversized_object[0x3fffffff];
NOINLINE unsigned oversized(const oversized_object *value
                            TAG("arg:nonnull") TAG("arg:readonly"))
{
 return *(const volatile unsigned *)&(*value)[0];
}
#endif
#if CASE == 14
struct scalar_record { unsigned first,second; };
const struct scalar_record record={7,5};
NOINLINE unsigned record_reader(const struct scalar_record *value)
{
 return *(const volatile unsigned *)&value->first +
        *(const volatile unsigned *)&value->second;
}
NOINLINE unsigned record_outer(const struct scalar_record *value)
{
 return record_reader(value);
}
#endif
#if CASE == 16
struct {
 __uint(type,BPF_MAP_TYPE_ARRAY);
 __uint(max_entries,1);
 __type(key,unsigned);
 __type(value,unsigned long);
} prefixes SEC(".maps");
struct flexible_record { void *prefix; unsigned tail[]; };
// An explicit bounded-memory interface keeps this extent-negative control
// separate from the independently optional untrusted scalar probe profile.
NOINLINE unsigned flexible_reader(const struct flexible_record *value TAG("arg:nonnull"))
{
 return *(const volatile unsigned *)&value->tail[0];
}
#endif
#if CASE == 12
struct protected_cell { struct bpf_spin_lock lock; unsigned value; };
struct {
 __uint(type,BPF_MAP_TYPE_ARRAY);
 __uint(max_entries,1);
 __type(key,unsigned);
 __type(value,struct protected_cell);
} cells SEC(".maps");
#endif
#if CASE == 2
#define INPUT TAG("arg:readonly")
#elif CASE == 1 || CASE == 4 || CASE == 5 || CASE == 7 || CASE == 15 || CASE == 17 || (CASE >= 9 && CASE <= 11)
#define INPUT TAG("arg:nonnull") TAG("arg:readonly")
#else
#define INPUT TAG("arg:nonnull")
#endif
NOINLINE unsigned sink(unsigned *value)
{
 *(volatile unsigned *)value=8;
 return 8;
}
#if CASE == 9 || CASE == 15
#define VALUE void
#elif CASE == 11
#define VALUE unsigned __attribute__((btf_type_tag("user")))
#elif CASE == 17
#define VALUE unsigned __attribute__((btf_type_tag("percpu")))
#else
#define VALUE unsigned
#endif
#if CASE == 10
#define EXTRA_INPUT TAG("arg:trusted")
#else
#define EXTRA_INPUT
#endif
NOINLINE unsigned leaf(const VALUE *value INPUT EXTRA_INPUT)
{
#if CASE == 2
 if(!value)return 9;
#endif
#if CASE == 1
 return ((const volatile unsigned *)value)[1];
#elif CASE == 4
 *(volatile unsigned *)value=8;
 return 8;
#elif CASE == 5
 return sink((unsigned *)value);
#elif CASE == 15
 return *(const volatile unsigned *)((const char *)value+byte_offset);
#else
 return *(const volatile unsigned *)value;
#endif
}
NOINLINE unsigned middle(const unsigned *value)
{
 return leaf(value);
}
NOINLINE unsigned outer(const unsigned *value)
{
 return middle(value);
}
NOINLINE unsigned probe(const unsigned *value TAG("arg:untrusted"))
{
 return leaf(value);
}
SEC("syscall") int control(void *context)
{
#if CASE == 2
 return leaf((void *)0);
#elif CASE == 1
 return leaf(&data);
#elif CASE == 3
 return outer((void *)0);
#elif CASE == 4 || CASE == 5
 unsigned writable=7;
 return leaf(&writable);
#elif CASE == 6
 unsigned key=0;
 unsigned short *short_value=bpf_map_lookup_elem(&short_values,&key);
 if(!short_value)return 0;
 return outer((const unsigned *)short_value);
#elif CASE == 7
 return probe(&data);
#elif CASE == 12
 unsigned key=0;
 struct protected_cell *cell=bpf_map_lookup_elem(&cells,&key);
 if(!cell)return 0;
 return leaf((const unsigned *)&cell->lock);
#elif CASE == 13
 unsigned small=7;
 return oversized((const oversized_object *)&small);
#elif CASE == 14
 return record_outer(&record);
#elif CASE == 16
 unsigned key=0;
 unsigned long *prefix=bpf_map_lookup_elem(&prefixes,&key);
 if(!prefix)return 0;
 return flexible_reader((const struct flexible_record *)prefix);
#else
 return outer(&data);
#endif
}
char LICENSE[] SEC("license")="GPL";
#ifdef NATIVE_ORACLE
int main(void) { return control((void *)0); }
#endif
