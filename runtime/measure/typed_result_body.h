// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifndef CASE
#define CASE 0
#endif
#ifndef BODY
#define BODY __attribute__((__noinline__))
#endif
#if CASE == 1
const struct file_operations private_ops={0};
#endif
#if CASE || defined(STORE_CONTROL)
#define RESULT_TAG __attribute__((btf_decl_tag("ret:ro_kernel_btf")))
#else
#define RESULT_TAG
#endif
#if CASE == 5
#define RESULT_TYPE const struct module *
#else
#define RESULT_TYPE const struct file_operations *
#endif
BODY RESULT_TAG RESULT_TYPE u_ops_result(unsigned choice)
{
#if CASE == 1
 return &private_ops;
#elif CASE == 2
 return (const struct file_operations *)1;
#elif CASE == 3
 return &generic_ro_fops+1;
#elif CASE == 4
 return (const struct file_operations *)&hex_asc;
#elif CASE == 5
 return generic_ro_fops.owner;
#elif CASE == 6
 return choice&1 ? (const struct file_operations *)1 : 0;
#else
 return choice&1 ? &generic_ro_fops : 0;
#endif
}
#if CASE == 0
BODY RESULT_TAG const struct file_operations *u_ops_forward(unsigned choice){return u_ops_result(choice);}
BODY unsigned u_ops_flags(unsigned choice)
{
 const struct file_operations *ops=u_ops_forward(choice);
 return ops ? ops->fop_flags : 0;
}
#endif
