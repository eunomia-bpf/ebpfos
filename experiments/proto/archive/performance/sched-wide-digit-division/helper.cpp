// SPDX-License-Identifier: GPL-2.0-only
#include "digits.h"
extern "C" unsigned long long digit_quotient(unsigned long long high,
 unsigned long long low,unsigned long long divisor) {
 return digit_division::divide(high,low,divisor).quotient;
}
