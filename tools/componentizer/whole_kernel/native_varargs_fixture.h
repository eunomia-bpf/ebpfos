// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
struct native_varargs_context {
 unsigned long values[10], reserved[12], count, results[5];
};
#ifdef __cplusplus
extern "C" {
#endif
unsigned long native_va_sum(unsigned, ...);
unsigned long native_va_six(unsigned long, unsigned long, unsigned long,
 unsigned long, unsigned long, unsigned long, ...);
unsigned long native_va_eight(unsigned long, unsigned long, unsigned long,
 unsigned long, unsigned long, unsigned long, unsigned long, unsigned long, ...);
unsigned long native_va_unused(unsigned, ...);
unsigned long native_va_mixed(void *, ...);
#ifdef __cplusplus
}
#endif
