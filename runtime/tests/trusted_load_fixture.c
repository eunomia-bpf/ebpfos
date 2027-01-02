// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>

__visible noinline unsigned long trusted_native_version(unsigned long value)
{
	return value + 1;
}
EXPORT_SYMBOL_GPL(trusted_native_version);
MODULE_LICENSE("GPL");
