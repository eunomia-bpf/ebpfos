// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
#define NOINLINE __attribute__((noinline))
const unsigned data=7;
struct record { unsigned first,second; };
const struct record record={7,5};
NOINLINE unsigned reader(const unsigned *value)
{
 return *(const volatile unsigned *)value;
}
NOINLINE unsigned forward(const unsigned *value) { return reader(value); }
NOINLINE unsigned outer(const unsigned *value) { return forward(value); }
NOINLINE unsigned nullable(const unsigned *value)
{
 if(!value)return 9;
 return *(const volatile unsigned *)value;
}
NOINLINE unsigned record_reader(const struct record *value)
{
 return *(const volatile unsigned *)&value->first +
        *(const volatile unsigned *)&value->second;
}
NOINLINE unsigned record_outer(const struct record *value) { return record_reader(value); }
NOINLINE unsigned probe(const unsigned *value __attribute__((btf_decl_tag("arg:untrusted"))))
{
 return outer(value);
}
#if CASE == 3
struct {
 __uint(type,BPF_MAP_TYPE_ARRAY);
 __uint(max_entries,1);
 __type(key,unsigned);
 __type(value,unsigned short);
} short_values SEC(".maps");
#endif
SEC("syscall") int control(void *context)
{
#if CASE == 1
 return outer((void *)0);
#elif CASE == 2
 return nullable((void *)0);
#elif CASE == 3
 unsigned key=0;
 unsigned short *value=bpf_map_lookup_elem(&short_values,&key);
 return value ? outer((const unsigned *)value) : 0;
#elif CASE == 4
 return probe(&data);
#elif CASE == 5
 return record_outer(&record);
#else
 return outer(&data);
#endif
}
char LICENSE[] SEC("license")="GPL";
#ifdef NATIVE_ORACLE
int main(void) { return control((void *)0); }
#endif
