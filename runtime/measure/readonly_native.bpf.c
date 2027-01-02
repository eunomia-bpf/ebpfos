// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
extern const char hex_asc[17] __ksym;
#if CASE == 5
/* The C qualifier cannot establish the lifetime of freed init storage. */
extern const char boot_command_line[2048] __ksym;
#elif CASE == 6
extern unsigned int nr_irqs __ksym;
#elif CASE == 7 || CASE == 9
typedef struct { unsigned char b[16]; } guid_t;
extern const guid_t guid_null __ksym;
#elif CASE == 8
/* A forged scalar view cannot erase the actual native pointer fields. */
struct bpf_map_ops { char source_view; };
extern const struct bpf_map_ops array_map_ops __ksym;
#endif
#if CASE == 4
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:18")))
#elif CASE == 8
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:1")))
#elif CASE == 9
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:17")))
#elif CASE == 6
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:4")))
#else
#define CONTRACT
#endif
__attribute__((noinline)) CONTRACT const char *native_bytes(void)
{
 __asm__ volatile("" : : : "memory");
#if CASE == 5
 return boot_command_line;
#elif CASE == 6
 return (const char *)&nr_irqs;
#elif CASE == 7 || CASE == 9
 return (const char *)&guid_null;
#elif CASE == 8
 return (const char *)&array_map_ops;
#else
 return hex_asc;
#endif
}
__attribute__((noinline)) CONTRACT const char *forward_bytes(void)
{
#if CASE == 1
 return native_bytes()+10;
#else
 return native_bytes();
#endif
}
SEC("syscall") int control(void *ctx)
{
 const char *bytes=forward_bytes();
#if CASE == 2
 return bytes[17];
#elif CASE == 3
 __asm__ volatile("" : "+r"(bytes));
 *(volatile char *)bytes='x';
 return bytes[0];
#elif CASE >= 4 && CASE != 7
 return 7;
#else
 return *(volatile const char *)bytes;
#endif
}
char LICENSE[] SEC("license")="GPL";
