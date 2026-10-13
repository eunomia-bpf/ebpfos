/* SPDX-License-Identifier: GPL-2.0-only */
/* Two hardware/test entries of one object; both call the same original Linux
 * component export directly. Linux source and owned mm layout are unchanged. */
#define rt_vm_reference rt_entry_a
#define RT_REFERENCE_HOLD_DELAY
#include "vm_reference_entry.c"
__attribute__((section("syscall"),used)) int rt_entry_b(struct rt_reference_call *request)
{ return rt_entry_a(request); }
