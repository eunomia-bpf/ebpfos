// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifndef CASE
#define CASE 0
#endif
#ifndef BODY
#define BODY __attribute__((__noinline__))
#endif
typedef struct { unsigned char b[8]; } small_guid_t;
struct pointer_guid { void *value; unsigned char pad[8]; };
#if CASE == 3
#define GUID_RESULT const small_guid_t *
#elif CASE == 4
#define GUID_RESULT const struct pointer_guid *
#elif CASE == 7
#define GUID_RESULT const void *
#else
#define GUID_RESULT const guid_t *
#endif
#if CASE == 1
#define RESULT_TAG __attribute__((btf_decl_tag("ret:ro_mem:8")))
#elif CASE == 2 || CASE == 4 || CASE == 6 || CASE == 7
#define RESULT_TAG __attribute__((btf_decl_tag("ret:ro_kernel_mem:16")))
#elif CASE == 5
#define RESULT_TAG __attribute__((btf_decl_tag("ret:ro_kernel_mem:17")))
#else
#define RESULT_TAG
#endif
#if CASE == 2
const guid_t private_guid={{0}};
#endif
BODY RESULT_TAG GUID_RESULT u_guid_result(unsigned choice)
{
 __asm__ volatile("" : : "r"(choice) : "memory");
#if CASE == 2
 return &private_guid;
#elif CASE == 3
 return (GUID_RESULT)(guid_null.b+8);
#elif CASE == 6
 return 0;
#else
 return (GUID_RESULT)&guid_null;
#endif
}
#if CASE == 0
BODY const guid_t *u_guid_forward(unsigned choice){return u_guid_result(choice);}
BODY const unsigned char *u_guid_byte(unsigned choice){return u_guid_result(choice)->b+(choice&15);}
#endif
