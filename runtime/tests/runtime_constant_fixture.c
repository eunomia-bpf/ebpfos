// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Original runtime-const macros, shared by native and compiler tests. */
#ifdef P_RUNTIME_UNIT
typedef int s32;
#define asm_inline __asm__ __inline__
#define __init __attribute__((section(".init.text")))
#define __bpf_kfunc __attribute__((noinline))
#else
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/init.h>
#include <linux/module.h>
#endif
#include <asm/runtime-const.h>

unsigned long p_runtime_value;
unsigned int p_runtime_shift;
#ifndef P_RUNTIME_UNIT
__bpf_kfunc_start_defs();
#endif
__bpf_kfunc unsigned long p_runtime_native_word(void)
{
 return runtime_const_ptr(p_runtime_value);
}
__bpf_kfunc unsigned int p_runtime_native_shift(unsigned int value)
{
 return runtime_const_shift_right_32(value,p_runtime_shift);
}
__bpf_kfunc unsigned long p_runtime_source_word(void)
{
 return p_runtime_value;
}
__bpf_kfunc void p_runtime_change_source(unsigned long value,unsigned int shift)
{
 p_runtime_value=value;p_runtime_shift=shift;
}
#ifndef P_RUNTIME_UNIT
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(p_runtime_functions)
BTF_ID_FLAGS(func,p_runtime_native_word)
BTF_ID_FLAGS(func,p_runtime_native_shift)
BTF_ID_FLAGS(func,p_runtime_change_source)
BTF_ID_FLAGS(func,p_runtime_source_word)
BTF_KFUNCS_END(p_runtime_functions)
static const struct btf_kfunc_id_set p_runtime_set={
 .owner=THIS_MODULE,.set=&p_runtime_functions,
};
#endif
int __init p_runtime_initialize(void);
int __init p_runtime_initialize(void)
{
 p_runtime_value=0x13579bdf2468ace0UL;p_runtime_shift=5;
 runtime_const_init(ptr,p_runtime_value);
 runtime_const_init(shift,p_runtime_shift);
#ifdef P_RUNTIME_UNIT
 return 0;
#else
 return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&p_runtime_set);
#endif
}
#ifndef P_RUNTIME_UNIT
late_initcall(p_runtime_initialize);
#endif
