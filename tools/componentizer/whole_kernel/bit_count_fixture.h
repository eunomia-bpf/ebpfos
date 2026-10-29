// SPDX-License-Identifier: GPL-2.0-only
#pragma once
struct bit_count_context {
 unsigned long input,reserved[21],counts[10];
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
#ifdef __cplusplus
}
#endif
