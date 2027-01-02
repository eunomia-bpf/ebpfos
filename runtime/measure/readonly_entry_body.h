// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifndef CASE
#define CASE 0
#endif
#ifndef ENTRY_BODY
#define ENTRY_BODY __attribute__((__noinline__))
#endif
#if CASE == 1 || CASE == 5 || CASE == 7
#define RESULT_TAG __attribute__((btf_decl_tag("ret:ro_kernel_mem:18")))
#elif CASE == 6
#define RESULT_TAG __attribute__((btf_decl_tag("ret:ro_kernel_mem:7"),btf_decl_tag("ret:ro_mem:7")))
#elif CASE == 9
#define RESULT_TAG __attribute__((btf_decl_tag("ret:ro_mem:17")))
#elif CASE == 4
#define RESULT_TAG __attribute__((btf_decl_tag("ret:ro_kernel_mem:1")))
#else
#define RESULT_TAG
#endif
#if CASE == 8
#define RESULT_TYPE const signed char *
#else
#define RESULT_TYPE const char *
#endif
#if CASE == 1 || CASE == 3
const char private_bytes[18]="0123456789abcdef";
#endif
#if CASE == 2
extern const char boot_command_line[2048] __attribute__((section(".ksyms")));
#endif
#if CASE == 4
extern unsigned nr_irqs __attribute__((section(".ksyms")));
#endif
ENTRY_BODY RESULT_TAG RESULT_TYPE u_readonly_result(unsigned choice)
{
 __asm__ volatile("" : : "r"(choice) : "memory");
#if CASE == 1 || CASE == 3
 return (RESULT_TYPE)private_bytes;
#elif CASE == 2
 return boot_command_line;
#elif CASE == 4
 return (RESULT_TYPE)&nr_irqs;
#elif CASE == 7
 return 0;
#else
 return (RESULT_TYPE)(choice&1 ? hex_asc_upper : hex_asc);
#endif
}

#if CASE == 0
#ifdef INVALID_OFFSET
__attribute__((btf_decl_tag("ret:ro_kernel_mem:2")))
#endif
ENTRY_BODY RESULT_TYPE u_readonly_forward(unsigned choice)
{
#ifdef INVALID_OFFSET
 return u_readonly_result(choice)+(choice&31);
#elif defined(BOUNDED_OFFSET)
 return u_readonly_result(choice)+(choice&15);
#else
 return u_readonly_result(choice)+10;
#endif
}

#endif
