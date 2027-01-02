// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* A small built-in control for native boot-time section processing. */
#undef MODULE
#include <linux/module.h>
#include <linux/init.h>

#undef module_init
#undef module_exit
#undef EXPORT_SYMBOL_GPL
#define module_init(function)
#define module_exit(function)
#define EXPORT_SYMBOL_GPL(symbol)
#include "native_sequence_control.c"
#include "native_sequence_aot_control.c"

static int __init asmjit_boot_init(void)
{
	int err = asmjit_init();

	if (!err)
		err = asmjit_aot_init();
	pr_info("ASMJIT boot status=%d\n", err);
	return err;
}

____define_initcall(asmjit_boot_init, asmjit_boot_stub, asmjit_boot_call, ".initcall7.init");
