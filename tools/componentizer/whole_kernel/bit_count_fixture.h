// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
struct bit_count_context {
 unsigned long input,reserved[21],counts[25];
};
#ifdef __cplusplus
extern "C" {
#endif
unsigned int clz32_zero(unsigned int);
unsigned int ctz32_zero(unsigned int);
unsigned int clz64_zero(unsigned long);
unsigned int ctz64_zero(unsigned long);
unsigned int clz32_nonzero(unsigned int);
unsigned int ctz32_nonzero(unsigned int);
unsigned int clz64_nonzero(unsigned long);
unsigned int ctz64_nonzero(unsigned long);
unsigned int pop32(unsigned int);
unsigned int pop64(unsigned long);
unsigned int div32_5(unsigned int);
unsigned int div32_7(unsigned int);
unsigned int div32_chain7(unsigned int);
unsigned int div32_chain19(unsigned int);
unsigned long shrink64(unsigned long);
unsigned int shrink32(unsigned int);
unsigned int div32_high(unsigned int);
unsigned int sdiv32_5(unsigned int);
unsigned int sdiv32_neg7(unsigned int);
unsigned int rem32_5(unsigned int);
unsigned int srem32_5(unsigned int);
unsigned long mask32_immediate(unsigned int);
unsigned long mask32_register(unsigned int, unsigned int);
unsigned long mask64_immediate(unsigned long);
unsigned long mask64_register(unsigned long, unsigned long);
#ifdef __cplusplus
}
#endif
