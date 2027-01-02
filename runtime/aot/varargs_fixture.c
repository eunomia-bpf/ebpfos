// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/stdarg.h>

__visible noinline unsigned long aot_variadic_sum(unsigned long count, ...)
{
 va_list arguments;
 unsigned long total = 0;
 va_start(arguments, count);
 for (unsigned long i = 0; i < count; i++) total += va_arg(arguments, unsigned long);
 va_end(arguments);
 return total;
}
EXPORT_SYMBOL_GPL(aot_variadic_sum);

__visible noinline unsigned long aot_variadic_oracle(unsigned long a, unsigned long b,
                                                    unsigned long c, unsigned long d)
{
 return aot_variadic_sum(4UL, a, b, c, d);
}
EXPORT_SYMBOL_GPL(aot_variadic_oracle);
MODULE_LICENSE("GPL");
