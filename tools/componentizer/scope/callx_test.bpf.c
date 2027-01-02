// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "callx_test_types.h"
extern const struct callx_test_ops *callx_test_operations(void) __ksym;
extern const struct callx_test_node *callx_test_object(void) __ksym;
extern unsigned long callx_test_native(unsigned long) __ksym;
extern unsigned long callx_test_native_small(unsigned long) __ksym;
extern unsigned long callx_test_native_byte(unsigned long) __ksym;
struct callx_test_state state;
SEC("syscall") int scalar_ok(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 callx_test_sum fn = ops->sum;
 unsigned long input = state.input;
 if (!fn) return 1;
 state.result = fn(input, input+1, input^0x55, input*3, input>>3);
 return 0;
}
SEC("syscall") int native_oracle(void *ctx)
{
 state.result = callx_test_native(state.input);
 return 0;
}
SEC("syscall") int pointer_argument(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 unsigned long (*fn)(const struct callx_test_node *) = ops->read;
 const struct callx_test_node *object = callx_test_object();
 if (!fn) return 1;
 state.result = fn(object);
 return 0;
}
SEC("syscall") int pointer_result(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 const struct callx_test_node *(*fn)(unsigned long) = ops->node;
 const struct callx_test_node *object;
 if (!fn) return 1;
 object = fn(state.input);
 state.result = object ? object->value : 0;
 return 0;
}
SEC("syscall") int missing_null_test(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 state.result = ops->sum(1,2,3,4,5);
 return 0;
}
SEC("syscall") int small_arguments(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 callx_test_small fn = ops->small;
 unsigned long input = state.input;
 if (!fn) return 1;
 state.result = fn((signed char)input,(unsigned short)(input>>5),(int)(input>>11),
                   (unsigned int)(input>>17),input*3);
 return 0;
}
SEC("syscall") int native_small_oracle(void *ctx)
{
 state.result = callx_test_native_small(state.input);
 return 0;
}
SEC("syscall") int small_result(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 callx_test_byte fn = ops->byte;
 if (!fn) return 1;
 state.result = (unsigned long)(long)fn(state.input);
 return 0;
}
SEC("syscall") int native_byte_oracle(void *ctx)
{
 state.result = callx_test_native_byte(state.input);
 return 0;
}
SEC("syscall") int callback_argument(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 unsigned long (*fn)(callx_test_sum,unsigned long) = ops->with_callback;
 callx_test_sum callback = ops->sum;
 if (!fn || !callback) return 1;
 state.result = fn(callback,state.input);
 return 0;
}
SEC("syscall") int mismatched_callback(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 unsigned long (*fn)(callx_test_sum,unsigned long) = ops->with_callback;
 callx_test_sum callback = (callx_test_sum)ops->byte;
 if (!fn || !callback) return 1;
 state.result = fn(callback,state.input);
 return 0;
}
SEC("syscall") int scalar_target(void *ctx)
{
 callx_test_sum fn = (callx_test_sum)state.input;
 state.result = fn(1,2,3,4,5);
 return 0;
}
SEC("syscall") int wrong_argument(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 typedef unsigned long (*wrong_fn)(const struct callx_test_node *,unsigned long,
                                   unsigned long,unsigned long,unsigned long);
 wrong_fn fn = (wrong_fn)ops->sum;
 const struct callx_test_node *object = callx_test_object();
 if (!fn) return 1;
 state.result = fn(object,2,3,4,5);
 return 0;
}
SEC("syscall") int changed_target(void *ctx)
{
 const struct callx_test_ops *ops = callx_test_operations();
 callx_test_sum fn = (callx_test_sum)((unsigned long)ops->sum+1);
 if (!fn) return 1;
 state.result = fn(1,2,3,4,5);
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
