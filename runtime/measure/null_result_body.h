// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifndef CASE
#define CASE 0
#endif
#ifndef BODY
#define BODY __attribute__((__noinline__))
#endif
#if CASE >= 1 && CASE <= 4 || CASE == 7
#define NULL_TAG __attribute__((btf_decl_tag("ret:null")))
#elif CASE == 5
#define NULL_TAG __attribute__((btf_decl_tag("ret:nulljunk")))
#elif CASE == 6
#define NULL_TAG __attribute__((btf_decl_tag("ret:null"),btf_decl_tag("ret:ro_mem:1")))
#else
#define NULL_TAG
#endif
#if CASE == 7
#define LEAF_RESULT unsigned long
#elif CASE == 6
#define LEAF_RESULT char *
#else
#define LEAF_RESULT void *
#endif
#if CASE == 8
#define FORWARD_RESULT const signed long *
#else
#define FORWARD_RESULT const unsigned long *
#endif
BODY NULL_TAG LEAF_RESULT u_null_leaf(unsigned choice)
{
 __asm__ volatile("" : : "r"(choice) : "memory");
#if CASE == 1
 return (void *)1;
#elif CASE == 2
 return choice&1 ? (void *)1 : 0;
#elif CASE == 3
 char local[8];return local;
#elif CASE == 4
 return bpf_get_current_task_btf();
#elif CASE == 10
 *(volatile unsigned long *)(unsigned long)choice=1;return 0;
#else
 return 0;
#endif
}
BODY FORWARD_RESULT u_null_forward(unsigned choice)
{
#if CASE == 7
 u_null_leaf(choice);return 0;
#else
 return (FORWARD_RESULT)u_null_leaf(choice);
#endif
}
BODY char *u_null_byte(unsigned choice)
{
 __asm__ volatile("" : : "r"(choice) : "memory");
 return 0;
}
