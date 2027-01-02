// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
struct native_call_clobber_context {
 unsigned long values[10], reserved[12], results[4];
};
#ifdef __cplusplus
extern "C" {
#endif
unsigned long call_carry64(unsigned long,unsigned long,unsigned long,
 unsigned long,unsigned long,unsigned long);
unsigned long call_carry32(unsigned long,unsigned long,unsigned long,
 unsigned long,unsigned long,unsigned);
unsigned long call_carry_pointer(unsigned long,unsigned long,unsigned long,
 unsigned long,void *,void *);
unsigned long call_carry_stack(unsigned long,unsigned long,unsigned long,
 unsigned long,unsigned long,unsigned long,unsigned long);
#ifdef __cplusplus
}
#endif
