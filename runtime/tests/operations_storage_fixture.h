/* SPDX-License-Identifier: GPL-2.0-only */
/* Separate source units deliberately retain the same local ELF name. */
struct v_storage_operations {long (*step)(long);long (*other)(long);};
extern long v_ops_step(long),v_ops_other(long);
#ifdef V_STORAGE_PRIVATE_METHOD
static __attribute__((__noinline__)) long v_storage_method(long value)
{
#ifdef V_OPS_SELECTED_SOURCE
#ifndef STORAGE_SELECTED_OFFSET
#define STORAGE_SELECTED_OFFSET 330
#endif
 return value+STORAGE_SELECTED_OFFSET;
#else
 return value+30;
#endif
}
#define STORAGE_STEP v_storage_method
#else
#define STORAGE_STEP v_ops_step
#endif
static const struct v_storage_operations methods
 __attribute__((used,section(".binding_methods")))={STORAGE_STEP,v_ops_other};
long STORAGE_READER(long value);
__attribute__((__noinline__,no_instrument_function))
long STORAGE_READER(long value)
{
 long (*callback)(long)=*(long (*const volatile *)(long))&methods.step;
 return callback(value);
}
