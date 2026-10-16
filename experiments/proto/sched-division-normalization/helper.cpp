// SPDX-License-Identifier: GPL-2.0-only
#include "normalize.h"
extern "C" unsigned long long digit_quotient(unsigned long long high,
 unsigned long long low,unsigned long long divisor) {
 return narrow_normalization::divide(high,low,divisor).quotient;
}
