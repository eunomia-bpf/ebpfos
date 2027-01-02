// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Test inputs and a native oracle, not a dispatcher on the compiler path.
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include "callx_test_types.h"
static unsigned long sum(unsigned long a, unsigned long b, unsigned long c,
                         unsigned long d, unsigned long e)
{
 return a*7+b*11+c*13+d*17+e*19;
}
static const struct callx_test_node object = { .value = 0x12345678UL };
static unsigned long read(const struct callx_test_node *node) { return node->value; }
static const struct callx_test_node *node(unsigned long input) { return input ? &object : NULL; }
static unsigned long small(signed char a,unsigned short b,int c,unsigned int d,unsigned long e)
{
 return (unsigned long)(long)a*7+(unsigned long)b*11+
        (unsigned long)(long)c*13+(unsigned long)d*17+e*19;
}
static signed char byte(unsigned long value) { return (signed char)(value^0x80); }
/* This is an ordinary fixture method with a callback argument. */
static unsigned long with_callback(callx_test_sum fn,unsigned long value)
{
 return fn(value,value+1,value^0x55,value*3,value>>3);
}
static const struct callx_test_ops operations = { sum, read, node, small, byte, with_callback };
__bpf_kfunc_start_defs();
__bpf_kfunc const struct callx_test_ops *callx_test_operations(void) { return &operations; }
__bpf_kfunc const struct callx_test_node *callx_test_object(void) { return &object; }
__bpf_kfunc unsigned long callx_test_native(unsigned long input)
{
 callx_test_sum fn = READ_ONCE(operations.sum);
 return fn(input, input+1, input^0x55, input*3, input>>3);
}
__bpf_kfunc unsigned long callx_test_native_small(unsigned long input)
{
 callx_test_small fn = READ_ONCE(operations.small);
 return fn((signed char)input,(unsigned short)(input>>5),(int)(input>>11),
           (unsigned int)(input>>17),input*3);
}
__bpf_kfunc unsigned long callx_test_native_byte(unsigned long input)
{
 callx_test_byte fn = READ_ONCE(operations.byte);
 return (unsigned long)(long)fn(input);
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(callx_test_ids)
BTF_ID_FLAGS(func, callx_test_operations)
BTF_ID_FLAGS(func, callx_test_object)
BTF_ID_FLAGS(func, callx_test_native)
BTF_ID_FLAGS(func, callx_test_native_small)
BTF_ID_FLAGS(func, callx_test_native_byte)
BTF_KFUNCS_END(callx_test_ids)
static const struct btf_kfunc_id_set callx_test_set = {
 .owner = THIS_MODULE, .set = &callx_test_ids,
};
static int __init callx_test_init(void)
{
 return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL, &callx_test_set);
}
static void __exit callx_test_exit(void) {}
module_init(callx_test_init);
module_exit(callx_test_exit);
MODULE_LICENSE("GPL");
